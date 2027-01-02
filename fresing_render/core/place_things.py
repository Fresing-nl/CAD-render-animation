"""What the planners of a real place propose, made ready for the project (task 1031b): the things along its streets
(``place_street``, 1020b) and the land between them in detail (``place_land``, 1020c). No Blender.

``land`` runs before the plants are placed: it writes the paint, the ditches, the plant layers and the fences into the place
itself – what the Outdoor tab has already and keeps. ``street`` runs after them, when every place is final. What stays loose – a lamp,
a sign, a car, a single tree – is a ``Thing``: ``blender/maker_things.py`` makes one object of each. Kinds without a shape in the
app yet are counted in ``Done.later`` and said, never left out in silence."""

from __future__ import annotations

import dataclasses
import math
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from . import area_pieces as A
from . import place_catalogue, place_land, place_street, real_water
from . import real_shapes as P
from . import scatter as S
from . import terrain as T
from .words import plural

AMOUNTS = ("OFF", "FEW", "USUAL", "MANY")
MOST = 4000                      # loose things in one place: more would make the file heavy
MONTH = 6
TREE = "broadleaf"               # a street's tree
# plant of the planner -> (layer, its kind, seed, name, how thick): what grows over an area goes into the Outdoor tab's layers
AREAS = {"beech": ("woods", "broadleaf", 1, "Trees", 1.0), "douglas_fir": ("conifers", "conifer", 2, "Conifers", 1.0),
         "hazel": ("scrub", "bush", 3, "Bushes", 0.7), "heather": ("scrub", "bush", 3, "Bushes", 0.5),
         "bramble": ("scrub", "bush", 3, "Bushes", 0.9),
         "meadow": ("grass", "grass", 4, "Grass", 1.0), "reed": ("grass", "grass", 4, "Grass", 1.0)}
SIGNS = {"give": 2.3, "stop": 2.4}                     # the middle of the plate, m up
WORDS = {"hedge": ("bush in a hedge", "bushes in hedges"), "sign": ("sign", "signs"), "line": ("line on a street", "lines on the streets"),
         "bay": ("parking bay", "parking bays"), "street": ("street tree", "street trees")}
LATER = {"car_park": "car park", "mark": "line of a sports ground"}


@dataclass
class Thing:
    """One loose thing. ``shape`` = what its mesh is made from (things with the same shape share it), ``at`` = its foot,
    ``turn`` about the upright, ``lean`` = the way up of the street under a car, ``high`` = its height (m; 0: as the shape is)."""
    id: str
    shape: tuple
    at: tuple
    turn: float = 0.0
    lean: tuple = (0.0, 0.0, 1.0)
    high: float = 0.0
    colour: tuple | None = None                        # sRGB, a car's paint


@dataclass
class Done:
    things: list = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)   # word -> how many
    later: Counter = field(default_factory=Counter)    # kinds the app cannot draw yet
    too_many: int = 0

    def add(self, word: str, th: Thing) -> None:
        if len(self.things) >= MOST:
            self.too_many += 1
            return
        self.things.append(th)
        self.counts[word] += 1

    def notes(self) -> list:
        out = []
        if self.counts:
            out.append("Put in: " + ", ".join(plural(n, *WORDS.get(w, (w,))) for w, n in self.counts.items()))
        if self.later:
            out.append("Not drawn yet: " + ", ".join(plural(n, LATER[k], "lines of a sports ground" if k == "mark" else None)
                                                    for k, n in self.later.items()))
        if self.too_many:
            out.append(f"{plural(self.too_many, 'loose thing')} left out: a place takes {MOST:,}")
        return out


# ------------------------------------------------------------------------------------------------------------- the land

def _strip(t, piece) -> tuple:
    """(window, 0 … 1: how much of each ground point the turned rectangle of ``piece`` covers). A wheel track is narrower than
    the ground's points lie apart: it shows fainter, never in dots."""
    x, y = piece["place"][:2]
    long, wide = piece["size"][:2]
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    bx, by = abs(c) * long / 2 + abs(s) * wide / 2 + t.step, abs(s) * long / 2 + abs(c) * wide / 2 + t.step
    win = t.window(x - bx, y - by, x + bx, y + by)
    if win is None:
        return None, None
    X, Y = t.grid(win)
    u, v = np.abs((X - x) * c + (Y - y) * s), np.abs((Y - y) * c - (X - x) * s)

    def cover(d, size):
        return np.clip((size + t.step) / 2 - d, 0.0, min(size, t.step)) / t.step
    return win, cover(u, long) * cover(v, wide)


def _paint(t, win, share, shares: dict) -> None:
    kinds = [k.kind for k in t.slots]
    slots = {kinds.index(k): v for k, v in shares.items() if k in kinds and v > 0.0}
    whole = sum(slots.values())
    if not whole:
        return
    for i in range(T.SLOTS):
        a = t.paint[i][win]
        t.paint[i][win] = a + share.astype(a.dtype) * (slots.get(i, 0.0) / whole - a)


def _layer(t, sc, plant: str) -> tuple:
    lid, kind, seed, name, thick = AREAS[plant]
    ly = sc.layer(lid)
    if ly is None:
        if len(sc.layers) >= S.MAX_LAYERS:
            return None, 0.0
        ly = S.Layer(lid, kind, seed=seed, name=name)
        sc.layers.append(ly)
        sc.tiles[lid] = {}
    return t.channel(ly.channel), thick


def _clear(t, sc, m, grass: bool) -> None:
    """The coarse plants of the first plan go from a plot worked out in detail; the map's own single trees stay."""
    for ly in sc.layers:
        if ly.id != "trees" and (grass or ly.kind != "grass") and ly.channel in t.channels:
            t.channels[ly.channel][m] = 0.0


def _along(piece):
    """The places of a row's plants: (x, y) down its middle."""
    long, gap = piece["size"][0], piece["spacing"]
    n = max(1, int(long / gap))
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    for k in range(n):
        d = (k - (n - 1) / 2) * gap
        yield piece["place"][0] + c * d, piece["place"][1] + s * d


def land(pl, sc, source, country: str = "", water=None) -> Done:
    """The land between the streets of ``pl`` in detail: written into its ground and into the plant layers ``sc``; single trees
    come back as things. ``source`` = the map it was made from."""
    t, done = pl.terrain, Done()
    pieces = place_land.build(pl, source=source, country=country or "", month=MONTH, waters=water)["pieces"]
    g = P.Grid.of(t)
    deep = [p for p in pieces if p["kind"] == "ditch"]
    if deep:
        everywhere = np.ones(t.shape, bool)              # (the planner keeps them off water, houses and streets)
        for p in deep:
            c, s, h = math.cos(p["turn"]), math.sin(p["turn"]), p["size"][0] / 2
            x, y = p["place"][:2]
            real_water._ditch(g, t.base, np.array([(x - c * h, y - s * h), (x + c * h, y + s * h)]), p["size"][1], p["size"][2],
                              everywhere)
        done.counts["ditch"] = len(deep)
    trees = []
    for p in pieces:
        kind = p["kind"]
        if kind in LATER:
            done.later[kind] += 1
        elif kind == "paint":
            if "runs" in p:
                m = place_land.mask(t, p)
                _paint(t, m, np.ones(int(m.sum())), p["shares"])
                if "orchard" in p:
                    _clear(t, sc, place_land.orchard_mask(t, p), False)
                if p.get("replace_scatter"):
                    _clear(t, sc, m, p["shares"].get("grass", 0.0) < 0.9)
            else:
                win, share = _strip(t, p)
                if win is not None:
                    _paint(t, win, share, p["shares"])
        elif kind == "scatter" and ("runs" in p or p["role"] == "vine_row"):
            ch, thick = _layer(t, sc, p["plant"])
            if ch is None:
                continue
            if "runs" in p:
                ch[place_land.mask(t, p)] = T.snap_channel(np.array([thick]))[0]
            else:                                          # (thousands of vines: a layer, not as many objects)
                win, share = _strip(t, p)
                if win is not None:
                    ch[win] = np.maximum(ch[win], T.snap_channel(thick * share))
        elif kind == "scatter":
            trees += [(p, f"{p['id']}/{k}", at, k) for k, at in enumerate(_along(p))]
        elif kind == "plant":
            trees.append((p, p["id"], tuple(p["place"][:2]), p["variant"]))
        elif kind == "fence":
            st = A.Fence(**place_land.fence_settings(p), style="mesh")
            try:
                T._checked(st)
            except T.TerrainError:
                continue
            t.stamps.append(st)
            st.on_ground(t)
            done.counts["fence"] += 1
    # A plant layer changes scatter only. Replaying all the streets and
    # buildings is needed only if a piece can change the ground itself.
    if deep or any(p["kind"] in ("paint", "fence") for p in pieces):
        t.refresh_all()
    else:
        t._dirty(t.whole())
    for p, key, at, k in trees:
        done.add("hedge" if p["role"] == "hedge" else "tree",
                 Thing(key, ("plant", p["plant"], int(k) % 4), (*at, float(t.height(*at))), p["turn"] + 2.4 * k, high=p["size"][2]))
    return done


# ---------------------------------------------------------------------------------------------------------- the streets

class _Top:
    """The height of what one stands on: the street's own surface, beside it the ground. Where a steep bank
    covers the pavement, the bank."""

    def __init__(self, t):
        self.t = t
        self.roads = {s.id: s for s in t.stamps if s.KIND == "road"}

    def __call__(self, rid: str, x, y) -> np.ndarray:
        x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
        z = np.asarray(self.t.height(x, y), float)
        r = self.roads.get(rid)
        if r is None:
            return z
        s, o, a, near = r.locate(x, y)
        on = near & (np.abs(o) <= r.edge) & (a <= 0.01)
        return np.where(on, np.maximum(r.section(s, o), z), z)


def _wheels(top, piece) -> tuple:
    """(foot, way up) of a car on the street: a plane through its four wheels."""
    x, y = piece["place"][:2]
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    u, v = 0.3 * piece["size"][0], 0.42 * piece["size"][1]
    a, b = np.array([u, u, -u, -u]), np.array([v, -v, v, -v])
    z = top(piece["road"], x + c * a - s * b, y + s * a + c * b)
    along, across = float((z[0] + z[1] - z[2] - z[3]) / (4 * u)), float((z[0] - z[1] + z[2] - z[3]) / (4 * v))
    n = np.array([-(c * along - s * across), -(s * along + c * across), 1.0])
    return (x, y, float(z.mean())), tuple(n / np.linalg.norm(n))


def _lines(piece) -> list:
    """The outlines of a painted line or bay in the piece's own metres (x along the traffic, y across), the first corner first."""
    long, wide = piece["size"][:2]
    if piece["kind"] == "bay":
        w = 0.1
        return [[(-long / 2, side - w / 2), (long / 2, side - w / 2), (long / 2, side + w / 2), (-long / 2, side + w / 2)]
                for side in (-wide / 2, wide / 2)] + \
               [[(end - w / 2, -wide / 2), (end + w / 2, -wide / 2), (end + w / 2, wide / 2), (end - w / 2, wide / 2)]
                for end in (-long / 2, long / 2)]
    if piece.get("pattern") == "teeth":                    # the points look at the driver, who comes against the piece's own way
        n = max(1, int(wide / 0.75))
        return [[(-long / 2, y - 0.25), (long / 2, y), (-long / 2, y + 0.25)]
                for y in ((k - (n - 1) / 2) * 0.75 for k in range(n))]
    if piece.get("pattern") == "solid":
        return [[(-0.2, -wide / 2), (0.2, -wide / 2), (0.2, wide / 2), (-0.2, wide / 2)]]
    return place_street.broken_line(piece.get("pattern"), wide)


def painted(top, piece) -> tuple:
    """A line or bay as (corners from its foot, faces), 6 mm over the street."""
    x, y = piece["place"][:2]
    c, s = math.cos(piece["turn"]), math.sin(piece["turn"])
    V, F = [], []
    for ring in _lines(piece):
        a, b = np.array(ring).T
        parts = max(1, int(np.ptp(a) / 1.0), int(np.ptp(b) / 1.0)) if len(ring) == 4 else 1       # (it follows the crown)
        for k in range(parts):
            q = np.array(ring, float)
            if parts > 1:
                i = 0 if np.ptp(a) > np.ptp(b) else 1
                lo, hi = q[:, i].min(), q[:, i].max()
                q[:, i] = lo + (hi - lo) * (np.where(q[:, i] > (lo + hi) / 2, k + 1, k) / parts)
            F.append(tuple(range(len(V), len(V) + len(q))))
            V += [(c * u - s * v, s * u + c * v) for u, v in q]
    V = np.array(V)
    z = top(piece["road"], x + V[:, 0], y + V[:, 1])
    foot = float(top(piece["road"], x, y)[0])
    return (x, y, foot), np.column_stack([V, z - foot + 0.006]), F


def street(pl, sc, source, amount: str, country: str = "", water=None) -> Done:
    """The things along the streets of ``pl``, ``amount`` = "FEW" / "USUAL" / "MANY". ``sc``: the plants as they stand."""
    done = Done()
    top = getattr(pl.raw, "support", None) or _Top(pl.terrain)
    got = place_street.build(dataclasses.replace(pl, scatter=sc), source=source, country=country or "", amount=amount.capitalize(),
                             waters=water)
    for p in got["pieces"]:
        kind, x, y = p["kind"], *p["place"][:2]
        if kind in LATER:
            done.later[kind] += 1
            continue
        foot = tuple(p["place"])
        if kind in place_catalogue.FURNITURE:
            done.add(kind, Thing(p["id"], ("street", kind, p.get("profile", "default")), foot, p["turn"]))
        elif kind in ("car", "van"):
            at, up = _wheels(top, p)
            done.add(kind, Thing(p["id"], ("car", p["model"]), at, p["turn"], up, colour=tuple(p["colour"])))
        elif kind == "lamp":
            done.add("lamp", Thing(p["id"], ("lamp", round(p["size"][2], 2)), foot, p["turn"]))
        elif kind in SIGNS:
            done.add("sign", Thing(p["id"], ("sign", kind), foot, p["turn"]))
        elif kind == "bollard":
            done.add("bollard", Thing(p["id"], ("bollard", round(p["size"][2], 2)), foot, p["turn"]))
        elif kind == "tree":
            done.add("street", Thing(p["id"], ("plant", TREE, (p["variant"] - 1) % S.KINDS[TREE].variants), foot, p["turn"],
                                          high=p["size"][2]))
        elif kind in ("bay", "give_line", "stop_line"):
            at, V, F = painted(top, p)
            done.add("bay" if kind == "bay" else "line",
                     Thing(p["id"], ("paint", p["id"], tuple(map(tuple, V.round(4).tolist())), tuple(F)), at))
    return done
