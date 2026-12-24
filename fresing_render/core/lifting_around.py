"""What stands round a lift, piece by piece (task 0852l) – plain Python with NumPy, no Blender.

The surroundings are a few big meshes: one holds the quay's lamp posts, the ship's hull, her rail and her house. For a
clearance they are taken apart:

* ``split``: a mesh's triangles by what they are (``word_of``: the surroundings' material and role → "Container",
  "Ship's rail" …), each thing that stands by itself a ``Piece`` of its own.
* ``cut`` / ``crop`` / ``cut_at``: triangles cut by a plane, cut to a box, cut at a height.
* **What carries** (``carriers``): the ground, a floor or a deck UNDER the load or the crane is no obstacle; what stands
  on it or beside it is. In numbers: a carrier has a level; its part below the level does not count for something that
  is above the level, and counts for something lower (a load beside the ship's side, or lowered past the quay's
  edge). Its part above the level always counts. Something small the load stands on (a pallet, a cradle) does not count
  for the load at all, as before.
* ``section``: where triangles meet a plane – the quay's edge from above, the quay and the ship from the side.

A triangle set is an array (n, 3, 3), world metres, z up.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np

# what the surroundings' materials are (the longest key that fits counts); None: by the role alone
GROUND, QUAY, HULL, DECK = "Ground", "Quay", "Ship's hull", "Ship's deck"
HOUSE, FITTINGS, POST = "Ship's house", "Ship's fittings", "Steel post or frame"
SHIP_WORDS = {
    "hull": HULL, "ship_mark": HULL, "deck_sea": DECK, "rail_yellow": "Ship's rail", "ship_white": HOUSE,
    "ship_glass": HOUSE, "funnel": HOUSE, "ship_band": HOUSE, "lifeboat": "Ship's lifeboat",
    "raft": "Ship's lifeboat", "ship_gear": "Ship's deck gear",
}
WORDS = {
    "container": "Container", "bollard": "Bollard", "galvanized": POST, "lamp_head": "Lamp",
    "light": "Lamp", "light_housing": "Vehicle", "fence_wire": "Fence", "gate": "Gate", "barrier": "Barrier",
    "wall_panel_out": "Shed", "roof_out": "Shed", "glass_dark": "Shed", "plinth": "Shed or fence foot", "far_trees": "Tree",
    "cabinet_red": "Vehicle", "crane_yellow": "Vehicle", "machine_blue": "Vehicle", "deckhouse": "Vehicle or cabin",
    "wood": "Pallet or timber", "cardboard": "Boxes", "wrap": "Boxes", "rope": "Rope", "rubber": "Fender or tyre",
    "quay_wall": QUAY, "kerb": QUAY, "weeds": QUAY, "quay_used": QUAY, "quay_land": QUAY, "riprap": QUAY,
    "concrete": QUAY, "line_": QUAY, "rail_steel": QUAY,
}
OFFSHORE = ("QUAY", "DECK")                    # the surroundings with a ship
GROUND_ROLES = ("floor", "yard", "aisle", "rim", "floor_ways", "soil", "photo_ground")
ROLE_WORDS = {"structure": "Hall column", "high": "Hall roof steel or crane", "shell": "Hall wall or roof", "lights": "Lamp",
              "contents": "Hall equipment"}
SHIP = (HULL, DECK)
FIXED = (GROUND, QUAY, HULL)                         # one piece each, however many bodies they are drawn with

GROUND_SLACK = 0.15                            # m: ground counts for what is lowered further than this below it
BAND, BANDS = 0.5, 20                          # m, number: ground that rises on is cut in steps of this height
GROUND_UP = 0.5                                # m: ground up to this much higher than where the load or crane stands
DECK_UP = 0.15                                 # m: … a deck (weld seams, lashing plates)
TOUCH = 0.05                                   # m: standing on
DEEP = 0.10                                    # m: further inside than this is a collision, never a stand
BIG = 3.0                                      # m: a carrier that reaches this far past the load is a floor or a deck
JOIN = 0.03                                    # m: bodies of one kind this close together are one thing


@dataclass
class Piece:
    name: str
    tris: np.ndarray                           # (n, 3, 3)
    family: str = ""                           # "ground", "ship", or what it belongs to (a model's name)
    source: str = ""                           # the object it came from (its kind of obstacle is read there)
    own: bool = False                          # one of the app's surroundings (else a part or a prop)
    level: float | None = None                 # a carrier's level (m) …
    slack: float = TOUCH                       # … counts for what is lower than the level less this
    lo: np.ndarray = field(default=None)
    hi: np.ndarray = field(default=None)

    def __post_init__(self):
        self.tris = np.asarray(self.tris, float).reshape(-1, 3, 3)
        if self.lo is None and len(self.tris):
            self.lo, self.hi = self.tris.min(axis=(0, 1)), self.tris.max(axis=(0, 1))

    def part(self, tris, **kw) -> "Piece":
        return Piece(self.name, tris, self.family, self.source, self.own, **kw)


def key_of(material: str) -> str:
    """"FR_env container_blue.001" -> "container_blue"."""
    m = re.sub(r"\.\d{3}$", "", str(material or ""))
    return re.sub(r"^FR[_ ]env[_ ]", "", m).strip().lower()


def word_of(kind: str, role: str, material: str) -> str:
    """What a face of the surroundings ``kind`` is, in plain words."""
    k = key_of(material)
    if kind in OFFSHORE:
        for table in (SHIP_WORDS, WORDS):
            hits = [w for w in table if k.startswith(w)]
            if hits:
                w = table[max(hits, key=len)]
                return DECK if w == QUAY and kind == "DECK" else w      # markings and boards on her deck
        if kind == "QUAY" and role in GROUND_ROLES:
            return QUAY
    if role in GROUND_ROLES:
        return GROUND
    if k.startswith("container"):
        return "Container"
    return ROLE_WORDS.get(role, "Surroundings")


def family_of(word: str) -> str:
    return "ground" if word in (GROUND, QUAY) else "ship" if word in SHIP else ""


# ---------------------------------------------------------------------------------------------------------------------
# cutting

def _cut(tris, axis: int, value: float) -> tuple:
    """((the part below, whose triangle each was), (the part above, …)) of triangles cut by ``axis`` = ``value``."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    ids = np.arange(len(t))
    d = t[:, :, axis] - value
    up = d > 0.0
    n = up.sum(axis=1)
    below, above = [(t[n == 0], ids[n == 0])], [(t[n == 3], ids[n == 3])]
    for lone_up in (True, False):
        pick = n == (1 if lone_up else 2)
        if not pick.any():
            continue
        s, ds, u, who = t[pick], d[pick], up[pick], ids[pick]
        first = np.argmax(u if lone_up else ~u, axis=1)         # the corner alone on its side comes first
        order = (first[:, None] + np.arange(3)) % 3
        s = np.take_along_axis(s, order[:, :, None], axis=1)
        ds = np.take_along_axis(ds, order, axis=1)
        a, b, c = s[:, 0], s[:, 1], s[:, 2]
        ab = a + (b - a) * (ds[:, 0] / (ds[:, 0] - ds[:, 1]))[:, None]
        ac = a + (c - a) * (ds[:, 0] / (ds[:, 0] - ds[:, 2]))[:, None]
        ab[:, axis] = ac[:, axis] = value
        one = np.stack([a, ab, ac], axis=1), who
        two = np.concatenate([np.stack([ab, b, c], axis=1), np.stack([ab, c, ac], axis=1)]), np.r_[who, who]
        (above if lone_up else below).append(one)
        (below if lone_up else above).append(two)
    return tuple((np.concatenate([x for x, _w in y]), np.concatenate([w for _x, w in y])) for y in (below, above))


def cut(tris, axis: int, value: float) -> tuple:
    """(the part below, the part above) of triangles cut by the plane ``axis`` = ``value``; faces keep their side."""
    (low, _a), (high, _b) = _cut(tris, axis, value)
    return low, high


def crop_with(tris, labels, lo, hi) -> tuple:
    """The part of the triangles inside the box ``lo`` … ``hi`` (x, y or x, y, z) and each piece's label."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    labels = np.asarray(labels)
    n = len(lo)
    keep = np.all((t.max(axis=1)[:, :n] >= lo) & (t.min(axis=1)[:, :n] <= hi), axis=1)
    t, labels = t[keep], labels[keep]
    for ax in range(n):
        if len(t) and float(t[:, :, ax].min()) < lo[ax]:
            t, who = _cut(t, ax, float(lo[ax]))[1]
            labels = labels[who]
        if len(t) and float(t[:, :, ax].max()) > hi[ax]:
            t, who = _cut(t, ax, float(hi[ax]))[0]
            labels = labels[who]
    return t, labels


def crop(tris, lo, hi) -> np.ndarray:
    """The part of the triangles inside the box ``lo`` … ``hi`` (x, y or x, y, z)."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    return crop_with(t, np.zeros(len(t), np.int8), lo, hi)[0]


def section(tris, point, normal) -> np.ndarray:
    """Where triangles meet the plane through ``point`` square to ``normal``: segments (m, 2, 3)."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    n = np.asarray(normal, float)
    d = (t - np.asarray(point, float)) @ n
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    pick = (d.min(axis=1) < 0) & (d.max(axis=1) > 0)
    t, d = t[pick], d[pick]
    if not len(t):
        return np.zeros((0, 2, 3))
    s = d > 0
    lone = np.where(s.sum(axis=1) == 1, np.argmax(s, axis=1), np.argmax(~s, axis=1))
    order = (lone[:, None] + np.arange(3)) % 3
    t = np.take_along_axis(t, order[:, :, None], axis=1)
    d = np.take_along_axis(d, order, axis=1)
    p = [t[:, 0] + (t[:, k] - t[:, 0]) * (d[:, 0] / (d[:, 0] - d[:, k]))[:, None] for k in (1, 2)]
    return np.stack(p, axis=1)


# ---------------------------------------------------------------------------------------------------------------------
# taking a mesh apart

def _joined(n: int, a, b) -> np.ndarray:
    """A number per item 0 … n - 1, the same for items joined by the pairs ``a[i]``, ``b[i]``."""
    lab = np.arange(n)
    a, b = np.asarray(a, np.int64), np.asarray(b, np.int64)
    while len(a):
        m = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, m)
        np.minimum.at(new, b, m)
        np.minimum.at(new, lab[a], m)
        np.minimum.at(new, lab[b], m)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    return lab


def things(tris) -> list:
    """The triangles of each thing that stands by itself: bodies that share corners, and bodies whose boxes are closer
    than ``JOIN`` (a container's ribs and its door bars)."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    if not len(t):
        return []
    _u, inv = np.unique(np.round(t.reshape(-1, 3), 4), axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    lab = _joined(int(inv.max()) + 1, np.r_[inv[:, 0], inv[:, 0]], np.r_[inv[:, 1], inv[:, 2]])[inv[:, 0]]
    ids, lab = np.unique(lab, return_inverse=True)
    n = len(ids)
    lo, hi = np.full((n, 3), np.inf), np.full((n, 3), -np.inf)
    np.minimum.at(lo, lab, t.min(axis=1))
    np.maximum.at(hi, lab, t.max(axis=1))
    a, b = [], []
    for i in range(0, n, 256):
        near = np.all((lo[i:i + 256, None] - JOIN <= hi[None]) & (hi[i:i + 256, None] + JOIN >= lo[None]), axis=2)
        x, y = np.nonzero(near)
        a.append(x + i)
        b.append(y)
    whole = _joined(n, np.concatenate(a), np.concatenate(b))[lab]
    order = np.argsort(whole, kind="stable")
    return [t[g] for g in np.split(order, np.flatnonzero(np.diff(whole[order])) + 1)]


def closed(tris) -> bool:
    """A body with an inside: every edge has a face on both sides. A hall's wall or a fence drawn as a sheet has none."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    if len(t) < 4:
        return False
    _u, i = np.unique(np.round(t.reshape(-1, 3), 4), axis=0, return_inverse=True)
    i = i.reshape(-1, 3)
    e = np.sort(np.concatenate([i[:, [0, 1]], i[:, [1, 2]], i[:, [2, 0]]]), axis=1)
    e = e[e[:, 0] != e[:, 1]]
    return bool(np.all(np.unique(e, axis=0, return_counts=True)[1] % 2 == 0))


def _is_deck(p) -> bool:
    return p.own and re.fullmatch(re.escape(DECK) + r"( \d+)?", p.name) is not None


def _tidied(pieces) -> list:
    """A container's door bars go with it, white steel lower than a man is no house, and paint on the hull is hull."""
    boxes = [p for p in pieces if p.name == "Container"]
    out, extra = [], {}
    for p in pieces:
        if p.name in (POST, "Rope"):
            k = next((i for i, c in enumerate(boxes) if np.all(p.lo >= c.lo - 2 * JOIN) and np.all(p.hi <= c.hi + 2 * JOIN)),
                     None)
            if k is not None:
                extra.setdefault(id(boxes[k]), []).append(p.tris)
                continue
        size = np.sort(p.hi - p.lo)
        if p.name == HOUSE and p.hi[2] - p.lo[2] < 2.0:
            p = Piece(FITTINGS, p.tris, "", p.source, True)
        elif p.name == "Bollard" and size[0] < 0.05:                     # draught marks, painted lines
            p = Piece(HULL, p.tris, "ship", p.source, True)
        out.append(p)
    return [p.part(np.concatenate([p.tris, *extra[id(p)]])) if id(p) in extra else p for p in out]


def split(tris, words, source: str = "") -> list:
    """[Piece] of a surroundings mesh: ``words`` = what each triangle is."""
    t = np.asarray(tris, float).reshape(-1, 3, 3)
    words = np.asarray(words, object)
    out = []
    for w in sorted(set(words.tolist())):
        mine = t[words == w]
        for x in ([mine] if w in FIXED else things(mine)):
            if len(x):
                out.append(Piece(w, x, family_of(w), source, True))
    return _tidied(out)


def merged(pieces) -> list:
    """The quay's (the ground's) and the hull's pieces of several objects as one piece each."""
    out, by = [], {}
    for p in pieces:
        if p.own and p.name in FIXED:
            by.setdefault(p.name, []).append(p)
        else:
            out.append(p)
    for name, ps in by.items():
        out.append(ps[0].part(np.concatenate([p.tris for p in ps])))
    return out


def numbered(pieces) -> None:
    """"Container" … -> "Container 1", "Container 2" where the surroundings have more than one, from west to east: the
    sheet's words and the plan view then mean the same one."""
    by: dict = {}
    for p in pieces:
        if p.own and p.name not in FIXED:
            by.setdefault(p.name, []).append(p)
    for name, ps in by.items():
        if len(ps) > 1:
            for i, p in enumerate(sorted(ps, key=lambda p: tuple(np.round(p.lo, 2)))):
                p.name = f"{name} {i + 1}"


# ---------------------------------------------------------------------------------------------------------------------
# what carries

def top_under(piece, lo, hi) -> float | None:
    """The highest point of ``piece`` within the plan box ``lo`` … ``hi`` (x, y), None: it is not under it."""
    if np.any(piece.hi[:2] <= lo) or np.any(piece.lo[:2] >= hi):
        return None
    t = crop(piece.tris, lo, hi)
    return float(t[:, :, 2].max()) if len(t) else None


def cut_at(piece, level: float, up: float, slack: float) -> list:
    """A carrier as its two parts: below ``level`` + ``up`` (does not count for what is above the level) and what
    rises above it (always counts)."""
    low, high = cut(piece.tris, 2, level + up)
    out = [piece.part(low, level=level, slack=slack)] if len(low) else []
    return out + ([piece.part(high)] if len(high) else [])


def stands(pieces, box, touches) -> tuple:
    """What a load with the world box ``box`` (lo, hi) stands on: ({number: the height of the load on it} of small
    things, {number: level} of floors and decks). ``touches``: the numbers of the pieces its surface touches. Followed downwards: a pallet, the
    deck under the pallet."""
    lo, hi = np.asarray(box[0], float), np.asarray(box[1], float)
    a, b = lo[:2] + TOUCH, hi[:2] - TOUCH
    mid = (lo[:2] + hi[:2]) / 2.0
    a, b = np.minimum(a, mid - 1e-3), np.maximum(b, mid + 1e-3)
    small, floors = {}, {}
    level, todo = float(lo[2]), {}
    for i, p in enumerate(pieces):
        if p.lo[2] <= lo[2] + TOUCH:
            z = top_under(p, a, b)
            if z is not None:
                todo[i] = z

    def big(p):
        return bool(np.any(lo[:2] - p.lo[:2] > BIG) or np.any(p.hi[:2] - hi[:2] > BIG))
    for i in list(todo):                                    # a cradle holds it higher than its lowest point
        if i in touches and todo[i] > lo[2] + TOUCH and not big(pieces[i]):
            small[i] = float(lo[2])
            level = min(level, float(pieces[i].lo[2]))
            del todo[i]
    found = True
    while found:
        found = False
        for i, z in list(todo.items()):
            if level - (TOUCH if level == lo[2] else DEEP) <= z <= lo[2] + TOUCH:
                del todo[i]
                found = True
                if big(pieces[i]):
                    floors[i] = z
                else:
                    small[i] = float(lo[2])
                    level = min(level, float(pieces[i].lo[2]))
    return small, floors


def carriers(pieces, levels: dict, ground: float) -> tuple:
    """(the pieces with what carries cut at its level, the number of the piece each came from): the ground (at the
    crane's own ground ``ground`` and wherever the load stands on it), the ship's hull at her lowest deck, every deck at
    its own height, and what ``levels`` ({number: [heights]}) says. What belongs to the same model as such a floor and
    lies wholly below it goes with it."""
    out, who = [], []
    decks = [float(p.hi[2]) for p in pieces if _is_deck(p)]
    below: dict = {}
    for i, zs in levels.items():
        if pieces[i].family and not pieces[i].own:
            below[pieces[i].family] = max([below.get(pieces[i].family, -np.inf), *zs])
    for i, p in enumerate(pieces):
        zs = list(levels.get(i, ()))
        if p.family == "ground":
            got = _steps(p, [*zs, ground])
        elif _is_deck(p):
            got = [p.part(p.tris, level=float(p.hi[2]), slack=DECK_UP)]
        elif p.own and p.family == "ship" and (decks or zs):
            got = _bands(p, zs or [min(decks)], DECK_UP, DECK_UP)
        elif zs:
            got = _bands(p, zs, DECK_UP, DECK_UP)
        elif p.family in below and p.hi[2] <= below[p.family] + TOUCH:
            got = [p.part(p.tris, level=below[p.family], slack=DECK_UP)]
        else:
            got = [p]
        out += got
        who += [i] * len(got)
    return out, who


def _bands(p, zs, up, slack) -> list:
    """A carrier cut at every level it carries at: what lies up to the first counts below the first, what lies between
    two of them below the higher one, what rises above the last always."""
    out, rest = [], p
    for z in sorted(set(zs)):
        got = cut_at(rest, z, up, slack)
        out += [x for x in got if x.level is not None]
        rest = next((x for x in got if x.level is None), None)
        if rest is None:
            break
    return out + ([rest] if rest is not None else [])


def _steps(p, zs) -> list:
    """The ground: as ``_bands`` at the levels it carries at, and in steps of ``BAND`` where it rises on – a slope below
    a hanging load is no obstacle to it, the hill beside it is."""
    out = _bands(p, zs, GROUND_UP, GROUND_SLACK)
    if out and out[-1].level is None:
        top, rest = max(zs) + GROUND_UP, out.pop()
        for k in range(BANDS):
            low, high = cut(rest.tris, 2, top + BAND * (k + 1))
            if len(low):
                out.append(rest.part(low, level=top + BAND * (k + 1), slack=BAND))
            if not len(high):
                return out
            rest = rest.part(high)
        out.append(rest)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# words

def left_out_words(names) -> str:
    """"Not looked at: the water, grass." – "" when everything was."""
    names = list(dict.fromkeys(n for n in names if n))
    return f"Not looked at: {', '.join(names)}." if names else ""
