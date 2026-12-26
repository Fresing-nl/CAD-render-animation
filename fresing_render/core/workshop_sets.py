"""Looks that belong together (task 0820b): one click gives a hall – or one building of an estate – its walls, inner walls,
roof, floor, doors, the colour of its steel, its lamps and its age. Pure Python, no Blender.

- ``SETS`` – the seven sets (``LookSet``): old brick works, 1970s concrete, modern logistics hall, shipyard hall, farm shed,
  clean assembly hall, timber hall.
- ``apply(ws, set_id, number=0, rooms=None)`` – writes the set's choices into the workshop's own settings: the same choice
  strings the look rows write (``Wall.material``, ``Room.floor`` …), so every one of them can be changed by hand
  afterwards. What has no choice of its own goes into ``Room.more["looks"]`` (``workshop_looks.OWN``): the colours of the
  steel, the columns, the frames and the lamps, the ceiling, and the age of one building among others. It changes no wall,
  no roof shape and no door: only what they wear.
- **Shuffle** – ``number``: another colour, age and front within the set. 0 = the set as it is meant; every other number
  gives its own mix, always the same one (``variant``: plain arithmetic, no random numbers), and ``count(set_id)`` numbers
  in a row all differ. ``shuffle(ws, rooms)`` takes the next one.

The **front** of a building is its outer wall with the biggest doors (none: the longest), with every wall in line with it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from . import workshop as W
from . import workshop_looks as WL

OWN = WL.OWN
HINGED = ("door", "double", "gate")
LOW = 4.0                       # m of eaves under which a set's high-bay lamps are line lamps


@dataclass(frozen=True)
class LookSet:
    id: str
    words: str
    tip: str
    base: dict                  # the keys below with their standard
    colours: tuple              # each a dict laid over ``base``: another colour of the same hall
    fronts: tuple               # the front's wall choice; "" = as the other walls
    ages: tuple                 # weather words, the usual one first


# the keys of a variant: wall · lining · roof · roof_flat (the same on a flat roof) · floor · hinged (the look of doors and
# gates) · door (the doors' colour, every kind) · steel · column · frame · lamp_body · lamps · ceiling ("" = the roof's own)
KEYS = ("wall", "lining", "roof", "roof_flat", "floor", "hinged", "door", "steel", "column", "frame", "lamp_body", "lamps",
        "ceiling")

SETS = (
    LookSet("brickworks", "Old brick works",
            "Brick outside, whitewash inside, a tiled roof on boards, wood blocks on the floor, green steel and doors.",
            dict(wall="brick red", lining="brick_white", roof="roof_tiles", roof_flat="bitumen", floor="wood_blocks",
                 hinged="door_timber", door="RAL 6009", steel="RAL 6011", column="RAL 6011", frame="RAL 6009",
                 lamp_body="RAL 6009", lamps="highbay", ceiling="roof_boards"),
            (dict(),
             dict(wall="brick brown", door="RAL 3005", steel="RAL 7033", column="RAL 7033", frame="RAL 9001",
                  lamp_body="RAL 9005"),
             dict(wall="brick yellow", door="RAL 5011", steel="RAL 5014", column="RAL 5014", frame="RAL 9001",
                  lamp_body="RAL 5011", roof="roof_tiles #7c4431"),
             dict(wall="brick dark", door="RAL 8012", steel="RAL 3009", column="RAL 3009", frame="RAL 8012",
                  lamp_body="RAL 9005", roof="roof_tiles #4a4a4c", floor="floor_tiles"),
             dict(wall="brick grey", door="RAL 6004", steel="RAL 7032", column="RAL 7032", frame="RAL 6004",
                  lamp_body="RAL 6004", roof="corrugated", floor="concrete_worn")),
            ("", "brick_painted RAL 9001", "plaster RAL 1015"), ("used", "old")),
    LookSet("concrete70", "1970s concrete",
            "Concrete panels, a painted lower half inside, a patched floor, grey steel and doors in a loud colour.",
            dict(wall="concrete_panel", lining="half_paint RAL 6021", roof="fibre_cement", roof_flat="bitumen",
                 floor="concrete_patched", hinged="door_steel", door="RAL 2001", steel="RAL 7032", column="RAL 7032",
                 frame="RAL 8019", lamp_body="RAL 9001", lamps="line", ceiling=""),
            (dict(),
             dict(door="RAL 1006", lining="half_paint RAL 1014", frame="RAL 8014", steel="RAL 7030", column="RAL 7030"),
             dict(door="RAL 5007", lining="half_paint RAL 5024", frame="RAL 9006", steel="RAL 5024", column="RAL 5024"),
             dict(wall="cast_concrete", door="RAL 6010", lining="half_paint RAL 7044", frame="RAL 7022", steel="RAL 6011", column="RAL 6011"),
             dict(wall="block RAL 7044", door="RAL 3003", lining="half_paint RAL 3012", frame="RAL 9005", steel="RAL 7037", column="RAL 7037")),
            ("cast_concrete", "", "brick_painted RAL 7044"), ("old", "used")),
    LookSet("logistics", "Modern logistics hall",
            "Light sandwich panels with a front in three shades of one colour, solar panels, line lamps, light steel.",
            dict(wall="sandwich RAL 9006", lining="liner", roof="roof_solar", roof_flat="roof_solar", floor="concrete",
                 hinged="door_steel", door="RAL 7016", steel="RAL 7035", column="RAL 7035", frame="RAL 7016",
                 lamp_body="RAL 9016", lamps="line", ceiling=""),
            (dict(front="RAL 5012"),
             dict(front="RAL 6018", wall="sandwich RAL 9002", roof="trapezoid RAL 9006", roof_flat="bitumen"),
             dict(front="RAL 2004", wall="sandwich RAL 7016", door="RAL 9006", frame="RAL 9006"),
             dict(front="RAL 3020", wall="sandwich RAL 9010", steel="RAL 9006", column="RAL 9006"),
             dict(front="RAL 7004", wall="sandwich RAL 9007", door="RAL 1028", roof="trapezoid RAL 7035",
                  roof_flat="bitumen"),
             dict(front="RAL 5002", wall="sandwich RAL 7035", door="RAL 9002", frame="RAL 5002")),
            ("cassette_mix {front}", "cassette {front}", "perforated RAL 9006", "sandwich {front}"), ("new", "used")),
    LookSet("shipyard", "Shipyard hall",
            "Painted sheet with its rails and steel in sight, a worn floor, big gates in another colour, years of salt air.",
            dict(wall="trapezoid RAL 5014", lining="steel_rails", roof="corrugated", roof_flat="bitumen",
                 floor="concrete_worn", hinged="door_steel", door="RAL 5011", steel="RAL 3009", column="RAL 3009",
                 frame="RAL 5011", lamp_body="RAL 7001", lamps="highbay", ceiling="deck_liner"),
            (dict(),
             dict(wall="trapezoid RAL 9002", door="RAL 5005", frame="RAL 5005", steel="RAL 6011", column="RAL 6011"),
             dict(wall="trapezoid RAL 6021", door="RAL 6005", frame="RAL 6005", steel="RAL 7042", column="RAL 7042"),
             dict(wall="corrugated", door="RAL 3009", frame="RAL 7015", steel="RAL 7001", column="RAL 7001"),
             dict(wall="trapezoid RAL 3009", door="RAL 9002", frame="RAL 9002", steel="RAL 5014", column="RAL 5014",
                  roof="trapezoid RAL 7015"),
             dict(wall="trapezoid RAL 7001", door="RAL 1007", frame="RAL 7015", steel="RAL 1002", column="RAL 1002")),
            ("", "corrugated RAL 9002", "brick_painted RAL 9002"), ("old", "used")),
    LookSet("farm", "Farm shed",
            "Dark boards, fibre-cement roof, bare cladding and blocks inside, oil stains on the floor, painted board doors.",
            dict(wall="timber", lining="steel_rails RAL 7044", roof="fibre_cement", roof_flat="bitumen",
                 floor="concrete_stained", hinged="door_timber", door="RAL 6009", steel="galvanised", column="galvanised",
                 frame="RAL 9010", lamp_body="RAL 9016", lamps="line", ceiling="deck_liner"),
            (dict(),
             dict(wall="timber #3a2f28", door="RAL 9010", roof="roof_tiles", ceiling="roof_boards", lining="block"),
             dict(wall="corrugated", door="RAL 3011", roof="corrugated", frame="RAL 7015"),
             dict(wall="trapezoid RAL 6005", door="RAL 6005", roof="fibre_cement", frame="RAL 6005"),
             dict(wall="timber #6e2b22", door="#6e2b22", roof="trapezoid RAL 7016", frame="RAL 9010", lining="block"),
             dict(wall="larch", door="#5d4530", roof="roof_solar", roof_flat="roof_solar", frame="RAL 8014")),
            ("", "brick red", "block RAL 9001"), ("used", "old")),
    LookSet("assembly", "Clean assembly hall",
            "Smooth white panels with a perforated front, a planted flat roof, a grey epoxy floor, white steel.",
            dict(wall="cassette RAL 9016", lining="liner", roof="standing_seam", roof_flat="roof_green",
                 floor="epoxy RAL 7001", hinged="door_steel", door="RAL 7016", steel="RAL 9010", column="RAL 9010",
                 frame="RAL 7016", lamp_body="RAL 9016", lamps="line", ceiling=""),
            (dict(front="RAL 9006"),
             dict(front="RAL 7016", wall="cassette RAL 9006", door="RAL 9006", floor="epoxy RAL 7040"),
             dict(front="RAL 1035", wall="cassette RAL 9002", frame="RAL 8019", door="RAL 8019"),
             dict(front="RAL 9016", wall="cassette RAL 7016", frame="RAL 9006", steel="RAL 7016", column="RAL 7016"),
             dict(front="RAL 5009", wall="cassette RAL 9003", floor="epoxy_green", steel="RAL 9006", column="RAL 9006")),
            ("perforated {front}", "", "cassette_mix {front}", "larch"), ("new", "used")),
    LookSet("timber", "Timber hall",
            "Larch outside and inside under a boarded ceiling, a zinc or planted roof, dark steel.",
            dict(wall="larch", lining="larch", roof="standing_seam", roof_flat="roof_green", floor="concrete",
                 hinged="door_timber", door="#8a6440", steel="RAL 8019", column="RAL 8019", frame="RAL 7016",
                 lamp_body="RAL 9005", lamps="line", ceiling="roof_boards"),
            (dict(),
             dict(wall="larch #8c6844", roof="roof_green", door="RAL 7016", frame="RAL 9005", steel="RAL 9005",
                  column="RAL 9005"),
             dict(wall="timber #2c2826", lining="larch #c9a478", door="#b98a5a", frame="RAL 8019"),
             dict(wall="larch #c79a68", roof="roof_solar", roof_flat="roof_solar", lining="plaster RAL 9010",
                  steel="RAL 9010", column="RAL 9010", frame="RAL 9010", lamp_body="RAL 9016"),
             dict(wall="timber #5b4a3a", roof="roof_tiles #4a4a4c", door="RAL 6009", frame="RAL 6009")),
            ("", "standing_seam", "cast_concrete", "plaster RAL 9010"), ("used", "new")),
)
SET = {s.id: s for s in SETS}


# ----------------------------------------------------------------------------------------------------------------------
# a number -> a hall
# ----------------------------------------------------------------------------------------------------------------------

def _set(set_id: str) -> LookSet:
    s = SET.get(set_id)
    if s is None:
        raise W.WorkshopError(f"There is no set of looks called \"{set_id}\". There are: "
                              f"{', '.join(x.words for x in SETS)}.")
    return s


def count(set_id: str) -> int:
    """How many numbers in a row give different halls."""
    s = _set(set_id)
    return len(s.colours) * len(s.fronts) * len(s.ages)


def _mix(i: int, sizes: tuple) -> tuple:
    """Mix ``i`` of colours x fronts x ages as (colour, front, age)."""
    c, f, a = sizes
    return i % c, i // c % f, i // c // f % a


@lru_cache(maxsize=None)
def _step(sizes: tuple) -> int:
    """The stride through the mixes that meets every one once and repeats least from one Shuffle to the next: a colour
    or a front that comes back at once or after one other costs most, an age that stays three times a little. Whole
    numbers only: the same on every machine."""
    n = sizes[0] * sizes[1] * sizes[2]
    best = None
    for k in (k for k in range(1, n) if math.gcd(k, n) == 1):
        row = [_mix(i * k % n, sizes) for i in range(n)]
        cost = 0
        for i in range(n):
            x, y, z = row[i], row[i - 1], row[i - 2]
            cost += 8 * (x[0] == y[0]) + 3 * (x[0] == z[0]) + 6 * (x[1] == y[1]) + (x[1] == z[1])
            cost += x[2] == y[2] == z[2]
        if best is None or cost < best[0]:
            best = (cost, k)
    return best[1] if best else 1


def variant(set_id: str, number: int = 0) -> dict:
    """The set's choices (``KEYS``) with ``front`` and ``age`` for a number: 0 = the set as it is meant."""
    s = _set(set_id)
    n = count(set_id)
    sizes = (len(s.colours), len(s.fronts), len(s.ages))
    c, f, a = _mix((int(number) % n) * _step(sizes) % n, sizes)
    out = {**s.base, **s.colours[c]}
    out["front"] = s.fronts[f].format(front=out.get("front", "")).strip()
    out["age"] = s.ages[a]
    return out


# ----------------------------------------------------------------------------------------------------------------------
# onto a workshop
# ----------------------------------------------------------------------------------------------------------------------

def _outer(T, w):
    """(the wall's middle, its normal to the outside, its length) – None for a wall inside, a curved or a loose one."""
    mine = T.of_wall.get(w.id, ())
    if len(mine) != 1:
        return None
    s = T.segs[mine[0]]
    left, right = T.cover((s.j, True)), T.cover((s.j, False))
    if (left is None) == (right is None):
        return None
    n = (-s.dy, s.dx) if left is None else (s.dy, -s.dx)
    return ((s.ax + s.bx) / 2, (s.ay + s.by) / 2), n, s.L


def front_walls(ws, rooms=None, topo=None) -> list:
    """The ids of the walls of a building's front (``rooms``; None = every room): the outer wall with the biggest doors
    (none: the longest), and every outer wall in line with it."""
    T = topo or W._Topo(ws)
    walls = _walls(T, rooms)
    doors = {}
    for o in T.openings:
        if o.kind in ("roller", "sectional", "gate", "double"):
            doors[o.wall] = doors.get(o.wall, 0.0) + o.width * o.height
    seen = [(w, got) for w in walls for got in (_outer(T, T.walls[w]),) if got is not None]
    if not seen:
        return []
    first, (mid, n, _L) = max(seen, key=lambda x: (round(doors.get(x[0], 0.0), 3), round(x[1][2], 3), _back(x[0])))
    return sorted(w for w, (m, k, _l) in seen
                  if k[0] * n[0] + k[1] * n[1] > 0.999 and abs((m[0] - mid[0]) * n[0] + (m[1] - mid[1]) * n[1]) < 0.25)


def _back(text: str) -> tuple:
    """Sorts names backwards: of two equal walls the first name wins a ``max``."""
    return tuple(-ord(c) for c in text) + (1,)


def _rooms(T, rooms) -> list:
    """The room shapes a set dresses: those named (None = all) that stand in no other room – a box office in a hall
    keeps its own looks."""
    want = None if rooms is None else set(rooms)
    return [sh for sh in T.shapes if (want is None or sh.r.id in want) and sh.inside is None]


def _walls(T, rooms) -> list:
    out = []
    for sh in _rooms(T, rooms):
        for wid in list(T.loop_walls(sh)) + [T.segs[j].wall.id for j, _f in sh.spurs]:
            if wid not in out:
                out.append(wid)
    return sorted(out)


def apply(ws, set_id: str, number: int = 0, rooms=None) -> dict:
    """Give the rooms ``rooms`` (ids; None = the whole workshop) the set's looks; returns the ``variant`` used. ``ws`` is
    changed in place. The whole workshop's age goes into its one weather setting; one building's stays its own."""
    v = variant(set_id, number)
    T = W._Topo(ws)
    shapes = _rooms(T, rooms)
    ids = {sh.r.id for sh in shapes}
    mine = [r for r in ws.rooms if r.id in ids]
    whole = all(r.id in ids for r in ws.rooms if r.id in T.shape_of and T.shape_of[r.id].inside is None)
    walls = _walls(T, rooms)
    front = set(front_walls(ws, rooms, T)) if v["front"] else set()
    for w in ws.walls:
        if w.id in walls:
            w.material = v["front"] if w.id in front else v["wall"]
            w.lining = v["lining"]
    for o in ws.openings:
        if o.wall not in walls or o.kind == "window":
            continue
        look = v["hinged"] if o.kind in HINGED else WL.LEAF_FOR.get(o.kind, "")
        o.material = f"{look} {v['door']}".strip() if look else ""
    if whole:
        ws.weather = v["age"]
        WL.forget_ages(ws)
    for r in mine:
        if r.roof != "open":
            r.roof_material = v["roof_flat"] if r.roof == "flat" else v["roof"]
            r.lamps = "line" if v["lamps"] == "highbay" and r.eaves < LOW else v["lamps"]
        r.floor = v["floor"]
        own = {"set": set_id, "number": int(number)}
        own.update({k: v[k] for k in ("steel", "column", "frame", "lamp_body", "ceiling") if v.get(k)})
        if not whole:
            own["age"] = v["age"]
        r.more[OWN] = own
    return v


def read(ws, rid: str):
    """(set id, number) of the set room ``rid`` was given last, or None."""
    room = next((r for r in ws.rooms if r.id == rid), None)
    own = room.more.get(OWN) if room is not None and isinstance(room.more, dict) else None
    if not isinstance(own, dict) or own.get("set") not in SET:
        return None
    n = own.get("number")
    return own["set"], n if isinstance(n, int) and not isinstance(n, bool) else 0


def changed(ws, rooms=None) -> bool:
    """True when something the set gave these rooms was changed by hand since (the set's row then says so)."""
    T = W._Topo(ws)
    got = {read(ws, sh.r.id) for sh in _rooms(T, rooms)}
    if len(got) != 1 or None in got:
        return False
    again = W.from_data(W.to_data(ws))
    apply(again, *next(iter(got)), rooms=rooms)
    return W.to_data(again) != W.to_data(ws)


def shuffle(ws, rooms=None, set_id: str = "") -> int:
    """Another hall of the same set for these rooms: the next number. Returns it."""
    T = W._Topo(ws)
    got = next((g for sh in _rooms(T, rooms) for g in (read(ws, sh.r.id),) if g is not None), None)
    if not set_id and got is None:
        raise W.WorkshopError("Pick a set of looks first: Shuffle makes another hall of the same set.")
    sid = set_id or got[0]
    n = got[1] + 1 if got is not None and got[0] == sid else 1
    apply(ws, sid, n, rooms)
    return n


def forget(ws, rooms=None) -> None:
    """The rooms' frames, lamps, ceiling and age wear the standard again (the walls' and floors' own choices stay)."""
    want = None if rooms is None else set(rooms)
    for r in ws.rooms:
        if want is None or r.id in want:
            r.more.pop(OWN, None)
