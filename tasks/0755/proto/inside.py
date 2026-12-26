"""Study 0755 prototype: the inside of ONE building, as an option – rooms, a stair, doors, furniture by rules, and the
user's own product placed in a fitting room with room kept free round it, plus three cameras.

The rules (in this study's own words; the owner's own house builder showed which rules matter):
- a hall runs from the front door to the stair; upstairs a landing runs across the house at the stair's head, so every
  room touches the hall or the landing (its door) and an outer wall (its window);
- the stair is straight, rise ≤ 0.188 m, going ≥ 0.22 m, width ≥ 0.85 m (NL Bbl; UK ADK is looser) – its foot and its
  head each keep 0.9 m free in the hall / landing;
- furniture: against a wall unless it says middle; never in a door's 1.0 m swing zone; nothing taller than 1.0 m in
  front of a window; then a walking check on a 0.1 m raster – every door of a room must still reach every other with a
  person 0.4 m wide; an item that breaks a rule is left out (and named), never an error;
- the product goes first (it is the reason for the picture): its room by what it is, a wall spot near daylight with
  ``keep`` metres free in front and at its sides; the furniture then keeps out of that space.

Coordinates: the building's own frame; the inside is planned in the main rectangle of the outline, the front along
y = y0 (the generated and plot buildings are drawn that way; a map building turned to its frame is too).
"""

from __future__ import annotations

import math

import geom as G

RISE, GOING, STAIR_W = 0.188, 0.22, 0.90
HALL_W = 1.10            # a hall with no stair in it
WALKWAY = 0.90           # beside the stair: the hall is the stair + this (breaker 2: 1.10 left 0.10 m each side)
HOUSES = ("detached", "semi", "row", "farm")
ESSENTIAL = {"kitchen": "kitchen_units", "toilet": "wc", "bathroom": "basin", "main_bedroom": "double_bed",
             "bedroom": "single_bed", "living": "sofa"}
LANDING = 1.0
INNER_T = 0.10
DOOR_W, DOOR_H = 0.83, 2.11
SWING = 1.0

# furniture: (id, w, d, h, place, rooms, tall)  – made by code: boxes with a few parts
FURNITURE = {
    "living": [("sofa", 2.2, 0.9, 0.85, "wall"), ("armchair", 0.85, 0.85, 0.9, "wall"), ("tv_unit", 1.6, 0.45, 0.55, "wall"),
               ("table_low", 1.1, 0.6, 0.42, "middle"), ("bookcase", 0.9, 0.35, 1.9, "wall"),
               ("table_dining", 1.6, 0.9, 0.75, "middle"), ("plant", 0.45, 0.45, 1.2, "wall")],
    "kitchen": [("kitchen_units", 2.4, 0.62, 0.92, "wall"), ("fridge", 0.6, 0.65, 1.85, "wall"),
                ("table_small", 0.9, 0.7, 0.75, "middle")],
    "toilet": [("wc", 0.4, 0.65, 0.8, "wall"), ("basin", 0.45, 0.3, 0.85, "wall")],
    "main_bedroom": [("double_bed", 1.6, 2.1, 0.55, "wall"), ("wardrobe", 1.8, 0.6, 2.1, "wall"),
                     ("bedside", 0.45, 0.4, 0.5, "wall")],
    "bedroom": [("single_bed", 0.9, 2.0, 0.5, "wall"), ("desk", 1.2, 0.6, 0.75, "wall"), ("wardrobe", 1.0, 0.6, 2.0, "wall")],
    "bathroom": [("bath", 1.7, 0.75, 0.6, "wall"), ("basin", 0.6, 0.45, 0.85, "wall"), ("wc", 0.4, 0.65, 0.8, "wall")],
    "study": [("desk", 1.4, 0.7, 0.75, "wall"), ("bookcase", 0.9, 0.35, 1.9, "wall")],
    "cupboard": [], "hall": [("coat_hooks", 0.8, 0.3, 1.7, "wall")], "landing": [],
}


class Room:
    def __init__(self, rid, kind, floor, rect):
        self.id, self.kind, self.floor, self.rect = rid, kind, floor, [round(v, 3) for v in rect]
        self.doors = []          # [(x, y, axis 'x'|'y', other room id)]
        self.items = []          # [(id, x0, y0, x1, y1, h, turn)]
        self.left_out = []
        self.front = None        # the front door (x, y) when it opens into this room

    @property
    def area(self):
        x0, y0, x1, y1 = self.rect
        return (x1 - x0) * (y1 - y0)

    def as_dict(self):
        return {"id": self.id, "kind": self.kind, "floor": self.floor, "rect": self.rect, "doors": self.doors,
                "items": self.items, "left_out": self.left_out}


def _main_rect(d):
    parts = d["roof"]["parts"]
    if parts:
        return parts[0]["rect"]
    o = [tuple(p) for p in d["outline"]]
    if G.orthogonal(o):
        return G.rectangles(o)[0]
    return None


def plan(d: dict, product=None) -> dict:
    """The first layout whose checks pass – the hall at the front door, against the nearer side wall, against the
    other one (the owner's house builder also tries layouts until one passes its checks; here only three)."""
    if d["kind"] not in HOUSES:
        return {"rooms": [], "stair": None, "product": None, "cameras": [], "tried": 0,
                "problems": [f"The inside of a {d['kind']} is not in this prototype (houses only: "
                             f"{', '.join(HOUSES)})."]}
    if d["storeys"] > 2:
        return {"rooms": [], "stair": None, "product": None, "cameras": [], "tried": 0,
                "problems": [f"A house of {d['storeys']} storeys needs a stair that turns (or a second flight beside "
                             f"the first): not in this prototype (breaker 3)."]}
    tried = []
    for mode in ("door", "near", "far"):
        out = _plan(d, product, mode)
        out["tried"] = len(tried) + 1
        if not out["problems"]:
            return out
        tried.append(out)
    return min(tried, key=lambda o: len(o["problems"]))


def _plan(d: dict, product=None, mode="door") -> dict:
    """The inside's settings (rooms, stair, doors, furniture, product, cameras) – kept in ``d["inside"]`` only when the
    user switches it on. Returns ``{"rooms", "stair", "product", "cameras", "problems"}``."""
    problems = []
    r = _main_rect(d)
    if r is None:
        return {"rooms": [], "problems": ["The inside needs a building with right-angled corners (for now)."]}
    t = d["wall"]
    x0, y0, x1, y1 = r[0] + t, r[1] + t, r[2] - t, r[3] - t
    W, D = x1 - x0, y1 - y0
    fe = d["edges"][0] if d["edges"] else {"lines": ["D"], "bays": 1}
    # where the front door is (along x): the D bay of edge 0
    line = fe["lines"][0] if fe["lines"] else ""
    if "D" in line:
        b = line.index("D")
        ofs = d["outline"][0][0]
        Lfront = G.length((tuple(d["outline"][0]), tuple(d["outline"][1])))
        door_x = ofs + (b + 0.5) * Lfront / max(1, fe["bays"])
    else:
        door_x = x0 + W / 2
        problems.append("No front door on wall 0: the hall is put in the middle.")
    hw = STAIR_W + WALKWAY if d["storeys"] > 1 else HALL_W
    hx0 = min(max(door_x - hw / 2, x0), x1 - hw)
    if mode != "door":
        near_left = (hx0 - x0) <= (x1 - hx0 - hw)
        hx0 = x0 if near_left == (mode == "near") else x1 - hw
    hx1 = hx0 + hw
    # the front door must open into the hall (breaker round 2: the hall moved to a side wall, the door stayed and
    # opened into the kitchen). If it does not, the door moves to the bay of the front whose middle is in the hall –
    # a change to the OUTSIDE, returned in ``outside`` (the edits the caller applies with gen.edit) and said in words.
    outside = []
    if "D" in line and mode != "door":     # a hall up to 1.2 m wider reaches the door where it is (no outside change)
        if hx0 - x0 < 0.05 and hx1 < door_x + DOOR_W / 2 + 0.05 <= hx1 + 1.2:
            hx1 = door_x + DOOR_W / 2 + 0.05
        elif x1 - hx1 < 0.05 and hx0 > door_x - DOOR_W / 2 - 0.05 >= hx0 - 1.2:
            hx0 = door_x - DOOR_W / 2 - 0.05
    if "D" in line and not hx0 + DOOR_W / 2 - 1e-6 <= door_x <= hx1 - DOOR_W / 2 + 1e-6:
        bw = Lfront / max(1, fe["bays"])
        fits = [k for k in range(fe["bays"]) if hx0 + DOOR_W / 2 <= ofs + (k + 0.5) * bw <= hx1 - DOOR_W / 2]
        if fits and bw >= DOOR_W + 0.3:
            k = fits[0]
            new_line = list(line)
            new_line[b], new_line[k] = new_line[k], "D"
            outside = [(f"e0/s0/b{b}", line[k] if line[k] != "D" else "W"), (f"e0/s0/b{k}", "D")]
            problems_note = f"the front door moves from bay {b + 1} to bay {k + 1} to open into the hall"
            door_x = ofs + (k + 0.5) * bw
        else:
            problems.append("The front door does not open into the hall, and no bay of the front lies in the hall.")
    import kinds as K
    sp = K.spec(d["region"], d["kind"])
    rise_max, going = sp["stair"]
    out_min_bed = sp["bedroom_min"]
    sh = d["storey_h"]
    risers = math.ceil(sh / rise_max)
    run = (risers - 1) * going
    sa = y0 + 1.2                    # the stair's foot: 1.2 m in from the front door
    sb = sa + run                    # its head
    storeys = d["storeys"]
    if storeys > 1 and sb + LANDING > y1 - 2.4:
        problems.append(f"The house is {D:.1f} m deep inside; a stair of {run:.2f} m with its landing does not leave "
                        f"a room behind it.")
    if W < hw + 2.0:
        problems.append(f"The house is {W:.2f} m wide inside: no room beside a {hw:.2f} m hall.")
    at_left = hx0 - x0 < 0.05 or (x1 - hx1 >= 0.05 and hx0 - x0 <= x1 - hx1)
    sx0 = hx0 if at_left else hx1 - STAIR_W
    sbox = (sx0, sa, sx0 + STAIR_W, sb) if storeys > 1 else None
    rooms = []
    left = (x0, hx0) if hx0 - x0 > 0.5 else None
    right = (hx1, x1) if x1 - hx1 > 0.5 else None
    front_end = sb if storeys > 1 else min(y0 + 4.0, y1 - 3.0)
    # ground floor
    rooms.append(Room("hall", "hall", 0, (hx0, y0, hx1, front_end)))
    sides = [s for s in (left, right) if s]
    for k, (a, b) in enumerate(sides):
        if k == 0:
            # the toilet beside the hall, near the door; the kitchen the rest of the front
            tw = min(1.0, (b - a))
            ta, tb = (b - tw, b) if b <= hx0 + 1e-6 else (a, a + tw)
            rooms.append(Room("toilet", "toilet", 0, (ta, y0 + 0.0, tb, y0 + 1.6)))
            ka, kb = (a, b - tw) if b <= hx0 + 1e-6 else (a + tw, b)
            if kb - ka > 1.6:
                rooms.append(Room("kitchen", "kitchen", 0, (ka, y0, kb, front_end)))
                rooms.append(Room("meter", "cupboard", 0, (ta, y0 + 1.6, tb, front_end)))
            else:
                # too narrow for both side by side: the kitchen at the front (its window), the toilet behind it
                rooms.pop()
                rooms.append(Room("kitchen", "kitchen", 0, (a, y0, b, front_end - 1.3)))
                rooms.append(Room("toilet", "toilet", 0, (a, front_end - 1.3, b, front_end)))
        else:
            rooms.append(Room("study", "study", 0, (a, y0, b, front_end)))
    rooms.append(Room("living", "living", 0, (x0, front_end, x1, y1)))
    # upper floors
    for f in range(1, storeys):
        rooms.append(Room(f"landing{f}", "landing", f, (x0, sb, x1, sb + LANDING)))
        rooms.append(Room(f"void{f}", "cupboard", f, (hx0, y0, hx1, sa)))   # over the hall before the stair
        for k, (a, b) in enumerate(sides):
            kind = "main_bedroom" if k == 0 and b - a >= 2.7 else "bedroom"   # a double bed needs ~2.7 m
            if b - a < out_min_bed:
                kind = "study"                       # a box room
            rooms.append(Room(f"bed{f}_{k}f", kind, f, (a, y0, b, sb)))
        # the back: rooms across the width by target sizes
        back = (sb + LANDING, y1)
        bw = W
        n = 3 if bw >= 7.0 and (back[1] - back[0]) >= out_min_bed else 2
        if back[1] - back[0] < out_min_bed:
            n = 1
        kinds = ["bedroom", "bathroom", "bedroom"] if n == 3 else (["bathroom", "bedroom"] if n == 2 else ["bathroom"])
        share = {"bedroom": 1.0, "bathroom": 0.75}
        tot = sum(share[k] for k in kinds)
        xa = x0
        for j, kd in enumerate(kinds):
            xb = x1 if j == len(kinds) - 1 else round(xa + bw * share[kd] / tot, 2)
            rooms.append(Room(f"{kd}{f}_{j}b", kd, f, (xa, back[0], xb, back[1])))
            xa = xb
    # doors: each room to the hall / landing it touches, else to a neighbour on its floor
    by_floor = {}
    for rm in rooms:
        by_floor.setdefault(rm.floor, []).append(rm)
    for f, rs in by_floor.items():
        spine = next((q for q in rs if q.kind in ("hall", "landing")), None)
        for rm in rs:
            if rm is spine or rm.kind == "living" and f == 0 and spine is None:
                continue
            target = spine if spine is not None and _touch(rm.rect, spine.rect) else None
            if target is None:
                # never through a toilet, a bathroom or a cupboard (breaker 16)
                for q in rs:
                    if q is not rm and q.kind not in ("cupboard", "toilet", "bathroom") and _touch(rm.rect, q.rect):
                        target = q
                        break
            if target is None or rm is target:
                continue
            seg = _touch(rm.rect, target.rect)
            if seg is None:
                continue
            (ax, ay), (bx, by) = seg
            L = math.hypot(bx - ax, by - ay)
            if L < DOOR_W + 0.2:
                problems.append(f"{rm.id}: its wall with {target.id} is {L:.2f} m – too short for a door.")
                continue
            # the door near the corner nearest the spine's middle, 0.15 m from it – slid along the wall until the
            # 0.9 m in front of it on both sides is clear of the stair (breaker 2: a door behind the flight)
            u0 = 0.05 + DOOR_W / 2
            first_low = ((ay + by) / 2 > (target.rect[1] + target.rect[3]) / 2) if ax == bx else \
                ((ax + bx) / 2 > (target.rect[0] + target.rect[2]) / 2)
            us = [u0 + k * 0.05 for k in range(int((L - 2 * u0) / 0.05) + 1)]
            us = us + [L - u for u in us]
            if not first_low:
                us = [L - u for u in us]
            mid = None
            for u in us:
                if ax == bx:
                    p = (ax, min(ay, by) + u)
                    zone = (p[0] - 0.9, p[1] - DOOR_W / 2, p[0] + 0.9, p[1] + DOOR_W / 2)
                else:
                    p = (min(ax, bx) + u, ay)
                    zone = (p[0] - DOOR_W / 2, p[1] - 0.9, p[0] + DOOR_W / 2, p[1] + 0.9)
                if sbox is None or rm.kind == "cupboard" or not _ov(zone, sbox):
                    mid = p
                    break
            if mid is None:
                problems.append(f"{rm.id}: no place for its door to {target.id} clear of the stair.")
                continue
            axis = "y" if ax == bx else "x"
            rm.doors.append([round(mid[0], 3), round(mid[1], 3), axis, target.id])
            target.doors.append([round(mid[0], 3), round(mid[1], 3), axis, rm.id])
    # the living room opens from the hall on the ground floor (touch along the hall's back)
    # the stair against the hall's wall on the house's side (an outer / party wall when the hall is at a side), the
    # walkway beside it (sx0 above). The front door in the hall's list of doors: its swing keeps furniture away, the walking check starts there
    hall_room = next(q for q in rooms if q.id == "hall")
    hall_room.front = [round(door_x, 3), round(y0, 3)]
    stair = {"x0": sx0, "x1": sx0 + STAIR_W, "y0": sa, "y1": sb,
             "risers": risers, "rise": round(sh / risers, 4), "going": going, "rise_max": rise_max,
             "bedroom_min": out_min_bed} if storeys > 1 else None
    out = {"rooms": rooms, "stair": stair, "product": None, "cameras": [], "problems": problems,
           "inner": [x0, y0, x1, y1], "outside": outside,
           "notes": [problems_note] if outside else []}
    if product:
        place_product(d, out, product)
    for rm in rooms:
        furnish(d, out, rm)
    out["problems"] += check_inside(d, out)
    out["cameras"] = cameras(d, out)
    return out


def _touch(a, b, tol=0.02):
    """The shared stretch of two rectangles' sides (they lie side by side), or None."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    for xa, xb in ((ax1, bx0), (ax0, bx1)):
        if abs(xa - xb) < tol:
            lo, hi = max(ay0, by0), min(ay1, by1)
            if hi - lo > 0.3:
                return ((xa, lo), (xa, hi))
    for ya, yb in ((ay1, by0), (ay0, by1)):
        if abs(ya - yb) < tol:
            lo, hi = max(ax0, bx0), min(ax1, bx1)
            if hi - lo > 0.3:
                return ((lo, ya), (hi, ya))
    return None


# ------------------------------------------------------------------------------------------------ windows per room

def windows_of(d, rm):
    """(x0, y0, x1, y1) of each window / door to the outside in this room's outer walls on its floor (as gaps)."""
    import mesh as M
    o = [tuple(p) for p in d["outline"]]
    out = []
    x0, y0, x1, y1 = rm.rect
    t = d["wall"]
    for i, (a, b) in enumerate(G.edges(o)):
        L = G.length((a, b))
        ux, uy = G.direction((a, b))
        for ch, u0, u1, z0, z1 in M._openings(d, i, L, rm.floor):
            p0 = (a[0] + ux * u0, a[1] + uy * u0)
            p1 = (a[0] + ux * u1, a[1] + uy * u1)
            # is that stretch of the wall a side of this room (within the wall's thickness)?
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            if x0 - t - 0.05 <= mx <= x1 + t + 0.05 and y0 - t - 0.05 <= my <= y1 + t + 0.05 and \
                    (abs(mx - x0) < t + 0.05 or abs(mx - x1) < t + 0.05 or abs(my - y0) < t + 0.05 or
                     abs(my - y1) < t + 0.05):
                out.append((ch, min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1]), z0, z1))
    if rm.floor == 0:
        for an in d["extras"].get("annex", []):
            ax0, ay0, ax1, _ay1 = an["rect"]
            # the room opens into the extension (its back wall is open there); the extension's glass lights it
            if abs(y1 + t - ay0) < t + 0.05 and min(x1, ax1) - max(x0, ax0) > 1.0:
                out.append(("W", max(x0, ax0), y1, min(x1, ax1), y1 + 0.01, d["plinth"], d["plinth"] + 2.3))
    return out


# --------------------------------------------------------------------------------------------------- furniture

def _free(rm, box, out, d, h, extra=()):
    x0, y0, x1, y1 = rm.rect
    bx0, by0, bx1, by1 = box
    if bx0 < x0 + 0.02 or by0 < y0 + 0.02 or bx1 > x1 - 0.02 or by1 > y1 - 0.02:
        return False
    for it in rm.items:
        if _ov(box, it[1:5]):
            return False
    for k in extra:
        if _ov(box, k):
            return False
    # door swing zones (the front door too)
    for dx, dy, axis, _o in rm.doors + ([[rm.front[0], rm.front[1], "x", ""]] if rm.front else []):
        if axis == "x":
            z = (dx - DOOR_W / 2, dy - SWING, dx + DOOR_W / 2, dy + SWING)
        else:
            z = (dx - SWING, dy - DOOR_W / 2, dx + SWING, dy + DOOR_W / 2)
        if _ov(box, z):
            return False
    st = out.get("stair")
    if st and rm.floor in (0,) and _ov(box, (st["x0"] - 0.05, st["y0"] - 0.9, st["x1"] + 0.05, st["y1"] + 0.05)):
        return False
    if st and rm.floor >= 1 and _ov(box, (st["x0"] - 0.05, st["y0"], st["x1"] + 0.05, st["y1"] + 0.9)):
        return False
    pr = out.get("product")
    if pr and pr["room"] == rm.id and _ov(box, pr["keep"]):
        return False
    if h > 1.0:
        for w in windows_of(d, rm):
            if _ov(box, (w[1] - 0.35, w[2] - 0.35, w[3] + 0.35, w[4] + 0.35)):
                return False
    return True


def _ov(a, b, eps=1e-6):
    return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps


def _wall_spots(rm, w, dp, step=0.1):
    """Boxes of w x dp with their back against each wall of the room, turned to face in: (box, turn degrees)."""
    x0, y0, x1, y1 = rm.rect
    out = []
    n = int((x1 - x0 - w) / step) + 1
    for k in range(max(0, n)):
        a = x0 + 0.02 + k * step
        out.append(((a, y0 + 0.02, a + w, y0 + 0.02 + dp), 0))            # back on the front wall, faces +y
        out.append(((a, y1 - 0.02 - dp, a + w, y1 - 0.02), 180))
    n = int((y1 - y0 - w) / step) + 1
    for k in range(max(0, n)):
        b = y0 + 0.02 + k * step
        out.append(((x0 + 0.02, b, x0 + 0.02 + dp, b + w), 270))
        out.append(((x1 - 0.02 - dp, b, x1 - 0.02, b + w), 90))
    return out


def _walk_ok(rm, out, box):
    """Every door of the room still reaches every other through free floor for a person 0.4 m wide (the stair's
    flight is in the way on the hall's floor)."""
    doors = rm.doors + ([[rm.front[0], rm.front[1], "x", ""]] if rm.front else [])
    if len(doors) < 2:
        return True
    x0, y0, x1, y1 = rm.rect
    s = 0.1
    nx, ny = int((x1 - x0) / s), int((y1 - y0) / s)
    if nx <= 0 or ny <= 0:
        return False
    blocked = set()
    boxes = [it[1:5] for it in rm.items] + ([box] if box else [])
    st = out.get("stair")
    if st and rm.floor == 0 and rm.kind == "hall":
        boxes.append((st["x0"], st["y0"], st["x1"], st["y1"]))
    pr = out.get("product")
    if pr and pr["room"] == rm.id:
        boxes.append(pr["box"])
    for (bx0, by0, bx1, by1) in boxes:
        for i in range(max(0, int((bx0 - 0.2 - x0) / s)), min(nx, int((bx1 + 0.2 - x0) / s) + 1)):
            for j in range(max(0, int((by0 - 0.2 - y0) / s)), min(ny, int((by1 + 0.2 - y0) / s) + 1)):
                blocked.add((i, j))
    starts = []
    for dx, dy, _a, _o in doors:
        i = min(nx - 1, max(0, int((dx - x0) / s)))
        j = min(ny - 1, max(0, int((dy - y0) / s)))
        starts.append((i, j))
    seen = {starts[0]}
    todo = [starts[0]]
    while todo:
        i, j = todo.pop()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + di, j + dj)
            if 0 <= q[0] < nx and 0 <= q[1] < ny and q not in seen and q not in blocked:
                seen.add(q)
                todo.append(q)
    return all(st in seen for st in starts[1:])


def furnish(d, out, rm):
    for fid, w, dp, h, place in FURNITURE.get(rm.kind, []):
        best = None
        if place == "middle":
            x0, y0, x1, y1 = rm.rect
            # where it wants to be: a coffee table in front of the sofa, a dining table near the kitchen's door, else
            # the room's middle; then the nearest free spot on a 0.3 m raster of the whole room (the first version
            # looked only 1.2 m round the middle and left the dining table out of a 9 m living room)
            anchor = ((x0 + x1) / 2, (y0 + y1) / 2)
            sofa = next((it for it in rm.items if it[0] == "sofa"), None)
            if fid == "table_low" and sofa:
                anchor = ((sofa[1] + sofa[3]) / 2, (sofa[2] + sofa[4]) / 2)
            kd = next((dr for dr in rm.doors if dr[3] == "kitchen"), None)
            if fid == "table_dining" and kd:
                anchor = (kd[0], kd[1])
            spots = []
            nx_, ny_ = int((x1 - x0) / 0.3), int((y1 - y0) / 0.3)
            for a in range(nx_ + 1):
                for c in range(ny_ + 1):
                    px, py = x0 + a * 0.3, y0 + c * 0.3
                    for (ww, dd) in ((w, dp), (dp, w)):
                        spots.append((math.dist((px, py), anchor), (px - ww / 2, py - dd / 2, px + ww / 2, py + dd / 2)))
            spots.sort(key=lambda q: q[0])
            for _dist, box in spots:
                # a table in the middle keeps 0.6 m all round
                grown = (box[0] - 0.6, box[1] - 0.6, box[2] + 0.6, box[3] + 0.6)
                if grown[0] < x0 - 1e-6 or grown[1] < y0 - 1e-6 or grown[2] > x1 + 1e-6 or grown[3] > y1 + 1e-6:
                    continue
                if _free(rm, grown, out, d, h) and _walk_ok(rm, out, box):
                    best = (box, 0)
                    break
        else:
            spots = list(_wall_spots(rm, w, dp))
            sofa = next((it for it in rm.items if it[0] == "sofa"), None)
            if fid == "tv_unit" and sofa:      # the television faces the sofa: the wall spot nearest the opposite point
                x0, y0, x1, y1 = rm.rect
                opp = (x0 + x1 - (sofa[1] + sofa[3]) / 2, y0 + y1 - (sofa[2] + sofa[4]) / 2)
                spots.sort(key=lambda q: math.dist(((q[0][0] + q[0][2]) / 2, (q[0][1] + q[0][3]) / 2), opp))
            for box, turn in spots:
                if _free(rm, box, out, d, h) and _walk_ok(rm, out, box):
                    best = (box, turn)
                    break
        if best:
            (bx0, by0, bx1, by1), turn = best
            rm.items.append((fid, round(bx0, 3), round(by0, 3), round(bx1, 3), round(by1, 3), h, turn))
        else:
            rm.left_out.append(fid)


# ----------------------------------------------------------------------------------------------------- the product

def place_product(d, out, product):
    """``product`` = {"name", "w", "d", "h", "rooms": [kinds in order], "keep": metres free in front, "side": at the
    sides}. The room by kind; the spot against a wall, preferring daylight (a window within 2 m beside it) and the
    view from the room's door."""
    rooms = out["rooms"]
    for kind in product["rooms"]:
        cands = [r for r in rooms if r.kind == kind]
        for rm in sorted(cands, key=lambda r: -r.area):
            best = None
            for box, turn in _wall_spots(rm, product["w"], product["d"], step=0.05):
                k, s = product["keep"], product["side"]
                bx0, by0, bx1, by1 = box
                keep = {0: (bx0 - s, by0, bx1 + s, by1 + k), 180: (bx0 - s, by0 - k, bx1 + s, by1),
                        270: (bx0, by0 - s, bx1 + k, by1 + s), 90: (bx0 - k, by0 - s, bx1, by1 + s)}[turn]
                if not _free(rm, keep, out, d, product["h"] if product["h"] <= 1.0 else 0.5):
                    continue
                # daylight: the nearest window centre
                ws = [w for w in windows_of(d, rm) if w[0] in "WSB"]
                cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
                dl = min((math.hypot((w[1] + w[3]) / 2 - cx, (w[2] + w[4]) / 2 - cy) for w in ws), default=9.0)
                if product["h"] > 1.0 and any(_ov(box, (w[1] - 0.3, w[2] - 0.3, w[3] + 0.3, w[4] + 0.3)) for w in ws):
                    continue
                # seen from the door: distance from the first door, the further the better (whole view)
                dd = max((math.hypot(dx - cx, dy - cy) for dx, dy, _a, _o in rm.doors), default=0)
                score = abs(dl - 1.2) - 0.2 * dd
                if best is None or score < best[0]:
                    best = (score, box, turn, keep)
            if best:
                _s, box, turn, keep = best
                out["product"] = {"name": product["name"], "room": rm.id, "box": [round(v, 3) for v in box],
                                  "turn": turn, "h": product["h"], "keep": [round(v, 3) for v in keep]}
                return out["product"]
    out["problems"].append(f"No room of {', '.join(product['rooms'])} has a free wall for {product['name']}.")
    return None


# ----------------------------------------------------------------------------------------------------- checks

def check_inside(d, out):
    p = []
    rooms = out["rooms"]
    ids = {r.id: r for r in rooms}
    for r in rooms:
        x0, y0, x1, y1 = r.rect
        bmin = (out.get("stair") or {}).get("bedroom_min", 2.4)
        if min(x1 - x0, y1 - y0) < (bmin if r.kind.startswith("bedroom") else 0.8):
            p.append(f"{r.id} is {min(x1 - x0, y1 - y0):.2f} m across – too narrow for a {r.kind}.")
    # reachability per floor from the hall / landing (the stair joins the floors)
    for f in sorted({r.floor for r in rooms}):
        fr = [r for r in rooms if r.floor == f]
        spine = next((r for r in fr if r.kind in ("hall", "landing")), None)
        if spine is None:
            p.append(f"Floor {f} has no hall or landing.")
            continue
        seen = {spine.id}
        todo = [spine.id]
        while todo:
            q = ids[todo.pop()]
            for _x, _y, _a, other in q.doors:
                if other not in seen:
                    seen.add(other)
                    todo.append(other)
        for r in fr:
            if r.id not in seen and r.kind != "cupboard":
                p.append(f"{r.id} on floor {f} has no door – no way in.")
    # walking through: from the front door past the stair to every door of the hall (breaker 2)
    for r in rooms:
        if r.kind == "hall" and not _walk_ok(r, out, None):
            p.append(f"{r.id}: no way to a door past the stair and the furniture.")
    # a room without the one thing it is for (breaker 17)
    for r in rooms:
        need = ESSENTIAL.get(r.kind)
        if need and need not in [it[0] for it in r.items]:
            p.append(f"{r.id} ({r.kind}) has no room for its {need.replace('_', ' ')}.")
    st = out.get("stair")
    if st:
        # the stair's head must land on the landing, its foot in the hall
        hall = ids.get("hall")
        if hall and not (hall.rect[0] - 1e-6 <= st["x0"] and st["x1"] <= hall.rect[2] + 1e-6 and
                         st["y0"] - 0.9 >= hall.rect[1] - 1e-6 and st["y1"] <= hall.rect[3] + 1e-6):
            p.append("The stair's foot or its flight is not in the hall (it would run into a wall).")
        for f in range(1, d["storeys"]):
            ld = ids.get(f"landing{f}")
            if not ld or not (ld.rect[1] - 1e-6 <= st["y1"] and st["y1"] + 0.9 <= ld.rect[3] + 1e-6):
                p.append(f"The stair to floor {f} has no landing at its head.")
        if st["rise"] > st["rise_max"] + 1e-6:
            p.append(f"A step of {st['rise']:.3f} m is steeper than {st['rise_max']} m.")
    for r in rooms:
        if r.kind in ("living", "bedroom", "main_bedroom", "kitchen", "study") and not any(
                w[0] in "WSB" for w in windows_of(d, r)):
            p.append(f"{r.id} ({r.kind}) has no window.")
    return p


# ----------------------------------------------------------------------------------------------------- cameras

def cameras(d, out):
    """Three views of the product's room: inside (a normal room view from the far corner, 1.5 m up, 20 mm lens), cut
    away (outside the nearest outer wall, that wall left out of the picture) and the doll's house (from above at 55°,
    the floors above and the roof left out)."""
    pr = out.get("product")
    rm = next((r for r in out["rooms"] if pr and r.id == pr["room"]), None) or next(
        (r for r in out["rooms"] if r.kind == "living"), out["rooms"][0] if out["rooms"] else None)
    if rm is None:
        return []
    x0, y0, x1, y1 = rm.rect
    fz = d["plinth"] + rm.floor * d["storey_h"]
    tgt = ((pr["box"][0] + pr["box"][2]) / 2, (pr["box"][1] + pr["box"][3]) / 2, fz + pr["h"] * 0.6) if pr else \
        ((x0 + x1) / 2, (y0 + y1) / 2, fz + 1.0)
    # inside: the corner farthest from the target, 0.3 m in
    corners = [(x0 + 0.3, y0 + 0.3), (x1 - 0.3, y0 + 0.3), (x1 - 0.3, y1 - 0.3), (x0 + 0.3, y1 - 0.3)]
    c = max(corners, key=lambda q: math.hypot(q[0] - tgt[0], q[1] - tgt[1]))
    cams = [{"name": "room", "at": [c[0], c[1], fz + 1.5], "look": list(tgt), "lens": 18, "hide": []}]
    # cut away: the outer wall of the room farthest from the product, the camera 4 m outside it
    o = d["roof"]["parts"][0]["rect"] if d["roof"]["parts"] else G.bbox(d["outline"])
    sides = {"front": (y0 - o[1], (0, -1)), "back": (o[3] - y1, (0, 1)), "left": (x0 - o[0], (-1, 0)),
             "right": (o[2] - x1, (1, 0))}
    outer = [k for k, (gap, _n) in sides.items() if gap < d["wall"] + 0.05]
    if outer:
        far = max(outer, key=lambda k: abs((tgt[0] - (x0 + x1) / 2) * sides[k][1][0] +
                                           (tgt[1] - (y0 + y1) / 2) * sides[k][1][1]) * -1 + 0.0)
        # the wall facing away from the product's front is best: pick the side opposite to where the product looks
        if pr:
            look = {0: (0, 1), 180: (0, -1), 270: (1, 0), 90: (-1, 0)}[pr["turn"]]
            facing = [k for k in outer if sides[k][1][0] * look[0] + sides[k][1][1] * look[1] > 0.5]
            if facing:
                far = facing[0]
        n = sides[far][1]
        mid = ((x0 + x1) / 2 + n[0] * ((x1 - x0) / 2 + 4.5), (y0 + y1) / 2 + n[1] * ((y1 - y0) / 2 + 4.5))
        cams.append({"name": "cutaway", "at": [mid[0], mid[1], fz + 1.6], "look": list(tgt), "lens": 24,
                     "hide": [f"outer:{far}:{rm.floor}"]})
    # doll's house
    cx, cy = (o[0] + o[2]) / 2, (o[1] + o[3]) / 2
    dist = max(o[2] - o[0], o[3] - o[1]) * 1.25
    cams.append({"name": "dolls_house", "at": [cx - dist * 0.55, cy - dist * 0.75, fz + dist * 0.9],
                 "look": [cx, cy, fz], "lens": 30, "hide": [f"above:{rm.floor}"]})
    return cams


def as_settings(ins: dict) -> dict:
    """What would be saved in ``d["inside"]``: plain data."""
    return {"rooms": [r.as_dict() for r in ins["rooms"]], "stair": ins["stair"], "product": ins["product"],
            "cameras": ins["cameras"], "problems": ins["problems"]}
