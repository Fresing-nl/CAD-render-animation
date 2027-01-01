"""Names, telephone numbers and fleet numbers on vehicles (task 0883k; no Blender). Everything here is invented.

All letters stand in one picture, ``data/vehicle_letters.png`` (made by ``tools/make_vehicle_letters.py``), and the paint material draws them: no
mesh and no picture per vehicle. A company has a row in it: its name, with the line on its trade and its number below. ``free`` finds where a shape
has room for letters, once, when it is made; ``lay`` chooses size, place and ink so that one can read them on the paint under them.

Telephone numbers: 01632 960000 – 960999, which Ofcom keeps free for films (https://www.ofcom.org.uk/phones-and-broadband/phone-numbers/numbers-for-drama).
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

import numpy as np

from . import spec as SP

PICTURE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "vehicle_letters.png")
WIDE, NAME, LINE, DIGIT = 1024, 96, 48, 64            # pixels: a row's width, height of the name, of the line below it; a digit's width (NAME high, the last row)

# (name, line below it, look of the letters, sign beside it, the rows of ``paint.USES`` it suits). Added only at the end: a vehicle keeps its row's name.
COMPANIES = (
    ("Tamsloot", "INTERNATIONAL TRANSPORT  ·  01632 960 114", "heavy", "chevron", ("motorway",)),
    ("NORVAREL", "LOGISTICS  ·  01632 960 187", "wide", "disc", ("motorway", "town")),
    ("Brevholm & Zn.", "TRANSPORT  ·  STORAGE  ·  01632 960 203", "italic", "", ("motorway", "town")),
    ("QUILLANDER", "ROAD FREIGHT  ·  01632 960 241", "heavy", "bars", ("motorway",)),
    ("Ostrivel", "TEMPERATURE CONTROLLED  ·  01632 960 268", "round", "drop", ("motorway", "town")),
    ("VELDRANK", "EXPRESS  ·  01632 960 302", "italicheavy", "chevron", ("motorway", "van")),
    ("Halmerick", "GROUPAGE  ·  DISTRIBUTION  ·  01632 960 335", "round", "", ("motorway", "town")),
    ("Dorvenbeek", "FRUIT AND VEGETABLES  ·  01632 960 371", "serif", "drop", ("town", "van")),
    ("Bakkerij Zonnewold", "FRESH EVERY MORNING  ·  01632 960 390", "serif", "", ("town", "van")),
    ("LUMMERTON", "BUILDING MATERIALS  ·  01632 960 416", "heavy", "bars", ("site",)),
    ("Graverink", "GROUNDWORKS  ·  SAND  ·  GRAVEL  ·  01632 960 448", "heavy", "hexagon", ("site",)),
    ("STEENVAREN", "DEMOLITION  ·  01632 960 459", "wide", "", ("site",)),
    ("Kranovel", "CRANE HIRE  ·  LIFTING  ·  01632 960 502", "italicheavy", "hexagon", ("site", "heavy")),
    ("TORVEGAARD", "HEAVY TRANSPORT  ·  01632 960 527", "wide", "chevron", ("heavy",)),
    ("Zwaluwe & Orm", "EXCEPTIONAL LOADS  ·  01632 960 561", "heavy", "", ("heavy",)),
    ("Oudermare", "TOWN SERVICES  ·  01632 960 580", "round", "disc", ("municipal",)),
    ("RESCUE", "OUDERMARE", "wide", "", ("rescue",)),
    ("FIRE SERVICE", "OUDERMARE", "heavy", "", ("rescue",)),
    ("Voltarrin", "POWER AND WATER NETWORKS  ·  01632 960 634", "round", "drop", ("utility", "van")),
    ("WEGVANDER", "TRAFFIC SAFETY  ·  01632 960 657", "italicheavy", "", ("utility", "municipal")),
    ("Huurwel", "VAN AND TRUCK HIRE  ·  01632 960 700", "heavy", "disc", ("rental",)),
    ("rentavaro", "RENT ME  ·  01632 960 725", "round", "chevron", ("rental",)),
    ("J. Appelstee", "ELECTRICIAN  ·  01632 960 748", "italic", "", ("van",)),
    ("Loodwerk Fennis", "PLUMBING  ·  HEATING  ·  01632 960 773", "heavy", "drop", ("van",)),
    ("Schilderink", "PAINTERS SINCE 1974  ·  01632 960 806", "serif", "", ("van",)),
    ("Gebr. Wouderloo", "TRANSPORT  ·  EST. 1938", "old", "", ("old",)),
    ("A. Merrowby & Sons", "HAULAGE CONTRACTORS", "old", "", ("old",)),
    ("H. Tolvanger", "GENERAL CARRIER", "old", "", ("old",)),
    ("FIRE", "OUDERMARE", "heavy", "", ("fire",)),                      # said by a ready paint, never thrown: 0894d
    ("BRANDWEER", "OUDERMARE", "heavy", "", ("fire",)),
    ("FEUERWEHR", "OUDERMARE", "heavy", "", ("fire",)),
    ("Quarrelby Coaches", "DAY TRIPS  ·  HOLIDAYS  ·  01632 960 815", "italicheavy", "", ("coach",)),
    ("MERANVO", "COACH TRAVEL  ·  01632 960 838", "wide", "chevron", ("coach",)),
    ("Vaarlinde", "TRAVEL BY COACH  ·  01632 960 861", "serif", "disc", ("coach",)),
    ("Zwennemar Reizen", "GROUPS  ·  SCHOOLS  ·  CREWS  ·  01632 960 889", "round", "", ("coach",)),
    ("Lijnvaro", "THE REGION BY BUS  ·  01632 960 904", "round", "disc", ("city bus",)),
    ("Oudermare City Lines", "TICKETS  ·  01632 960 927", "italic", "", ("city bus",)),
)
HIGH = len(COMPANIES) * (NAME + LINE) + NAME


@lru_cache(maxsize=1)
def widths() -> dict:
    """How much of its row each name and line fills: ``{"name": [(width, height), …], "line": […], "digit": height}``, 0 … 1."""
    with open(PICTURE[:-3] + "json", encoding="utf-8") as f:
        return json.load(f)


def row_of(name: str) -> int:
    """The row of a company, or -1."""
    return next((i for i, c in enumerate(COMPANIES) if c[0] == name), -1)


def pick_name(seed, use: str, scheme: str = "") -> str:
    want = "old" if scheme == "old" else scheme if scheme in ("municipal", "rescue", "rental", "heavy", "utility") else use
    return SP.pick(seed, "name", [(c[0], 1) for c in COMPANIES if want in c[4]] or [(c[0], 1) for c in COMPANIES if "motorway" in c[4]])


# ------------------------------------------------------------------------------------------- where a shape has room
CELL = .05                                             # metres between two looks at the shape
ASPECT = 4.0                                           # a place is good when it is about this much wider than high


def largest(ok) -> tuple | None:
    """The rectangle of true cells (row 0 … row 1, column 0 … column 1, ends not counted) a line of letters gets largest in."""
    best, got = 0.0, None
    h, w = ok.shape
    for r0 in range(h):
        run = np.ones(w, bool)
        for r1 in range(r0, h):
            run &= ok[r1]
            if not run.any():
                break
            e = np.flatnonzero(np.diff(np.concatenate([[False], run, [False]]).astype(np.int8)))
            wide = e[1::2] - e[::2]
            i = int(wide.argmax())
            tall = r1 + 1 - r0
            score = min(tall, wide[i] / ASPECT) * (1 + .1 * min(1.0, tall * wide[i] / ok.size))
            if score > best:
                best, got = score, (r0, r1 + 1, int(e[2 * i]), int(e[2 * i + 1]))
    return got


def _closed(ok, n: int):
    """Gaps up to ``n`` cells wide along a row do not stop a line of letters (a door's joint, a lock rod)."""
    out = ok.copy()
    for k in range(1, n + 1):
        for a in range(1, k + 1):
            left, right = np.zeros_like(ok), np.zeros_like(ok)
            left[:, a:] = ok[:, :-a]
            b = k + 1 - a
            right[:, :-b] = ok[:, b:]
            out |= left & right
    return out


def _seen(parts, side: str) -> tuple:
    """What one sees of the shape from "left", "right" or "rear": per cell the part's number (-1 = nothing), is it flat paint, where the cells begin."""
    from mathutils.bvhtree import BVHTree
    V = np.concatenate([p.V for p in parts])
    n = np.cumsum([0] + [len(p.V) for p in parts])
    T = np.concatenate([p.T + k for p, k in zip(parts, n)])
    own = np.repeat(np.arange(len(parts)), [len(p.T) for p in parts])
    lo, hi = V.min(0), V.max(0)
    along = 1 if side == "rear" else 0
    a0, z0 = lo[along], lo[2]
    A, Z = np.arange(a0 + CELL / 2, hi[along], CELL), np.arange(z0 + CELL / 2, hi[2], CELL)
    d = {"left": (0, -1, 0), "right": (0, 1, 0), "rear": (1, 0, 0)}[side]
    k = 0 if side == "rear" else 1
    start = float(lo[k] - 1 if d[k] > 0 else hi[k] + 1)
    cast = BVHTree.FromPolygons(V.tolist(), T.tolist()).ray_cast
    who, flat, deep = np.full((len(Z), len(A)), -1), np.zeros((len(Z), len(A)), bool), np.full((len(Z), len(A)), np.nan)
    for i, z in enumerate(Z.tolist()):
        for j, a in enumerate(A.tolist()):
            at, nrm, f, _ = cast((start, a, z) if side == "rear" else (a, start, z), d)
            if f is not None:
                who[i, j] = own[f]
                flat[i, j] = abs(nrm[k]) > .6 and parts[own[f]].mat in ("body", "tarp")
                deep[i, j] = -abs(at[k] - start)
    return who, flat, deep, float(a0), float(z0)


def free(parts, what: str, hinge: float | None = None) -> list:
    """The places for letters of a shape: ``[["side" | "curtain" | "cab" | "rear", from, to, bottom, top], …]`` in its own coordinates – along x, at the rear along
    y, with x of the rear end last (else 0); those on the sides hold for both. ``what``: "cab", "body" (also a trailer), "van" (its front doors are its "cab"), "truck" (cab and body in one).
    ``hinge`` = x of a van's front doors' hinges."""
    parts = [p for p in parts if len(p.T)]
    out = []
    if not any(p.mat in ("body", "tarp") for p in parts):
        return out
    left, right = _seen(parts, "left"), _seen(parts, "right")
    ok = np.ones_like(left[1])
    for who, flat, deep, _a, _z in (left, right):
        if flat.any():
            flat = flat & (deep > np.nanpercentile(deep[flat], 90) - .12)
        ok &= _closed(flat, 3 if what == "body" else 1)
    X = left[3] + (np.arange(ok.shape[1]) + .5) * CELL
    door = np.broadcast_to((X < hinge - .05) & (X > hinge - 1.20) if hinge is not None else X > np.inf, ok.shape)
    zone = np.array([p.zone for p in parts] + [0])[left[0]]
    masks = {"cab": [("cab", ok)], "body": [("side", ok)], "van": [("side", ok & (X < (hinge if hinge is not None else np.inf) - 1.25)), ("cab", ok & door)], "truck": [("side", ok & (zone > .5)), ("cab", ok & (zone < .5))]}[what]

    def keep(name, got, a0, z0, small):
        if got is not None and (got[1] - got[0]) * CELL >= small and (got[3] - got[2]) * CELL >= 2 * small:
            out.append([name, *(round(float(v), 3) for v in (a0 + got[2] * CELL, a0 + got[3] * CELL, z0 + got[0] * CELL, z0 + got[1] * CELL)), 0.0])
    for name, m in masks:
        cloth = name == "side" and any(p.mat == "tarp" for p in parts)
        keep("curtain" if cloth else name, largest(m), left[3], left[4], .2 if name == "cab" else .3)
    if what != "cab":
        who, flat, deep, a0, z0 = _seen(parts, "rear")
        if flat.any():
            flat = flat & (deep > np.nanpercentile(deep[flat], 90) - .25)
        keep("rear", largest(_closed(flat, 3)), a0, z0, .3)
        if out and out[-1][0] == "rear":                         # and how far back its paint is
            out[-1][5] = round(float(min(p.V[:, 0].min() for p in parts)) - 1 - float(np.nanpercentile(deep[flat], 90)), 3)
    return out


def on_piece(parts, kind: str) -> list:
    """The free paint on one piece of a bus: ``[["tile", from, to, bottom, top, how far out]]`` on a piece of its "side" (drawn for the left), ``[["rear", …]]`` as in ``free``."""
    if kind == "rear":
        return [q for q in free(parts, "body") if q[0] == "rear"]
    parts = [p for p in parts if len(p.T)]
    if not any(p.mat == "body" for p in parts):
        return []
    _who, flat, deep, a0, z0 = _seen(parts, "left")
    if not flat.any():
        return []
    far = float(np.nanpercentile(deep[flat], 90))
    got = largest(_closed(flat & (deep > far - .012), 1))
    if got is None or (got[1] - got[0]) * CELL < .3:
        return []
    face = float(max(p.V[:, 1].max() for p in parts if p.mat == "body"))
    return [["tile", *(round(float(v), 3) for v in (a0 + got[2] * CELL, a0 + got[3] * CELL, z0 + got[0] * CELL, z0 + got[1] * CELL, face))]]


def along_side(tiles: dict) -> list:
    """One place for letters along a whole bus. ``tiles`` = {1: […], -1: […]}, the free paint of its pieces on the left and the right as (from, to, bottom, top, out, …): the
    stretch both sides have free where a line gets largest -> [["side", from, to, bottom, top, out, …]] (… = what the piece on the left at its middle came with)."""
    runs = {}
    for side, some in tiles.items():
        some, runs[side] = sorted(some, key=lambda q: q[0]), []
        for i, q in enumerate(some):
            a, b, z0, z1 = q[:4]
            runs[side].append((a, b, z0, z1))
            for r in some[i + 1:]:
                z0, z1 = max(z0, r[2]), min(z1, r[3])
                if r[0] - b > .12 or z1 - z0 < .3:
                    break
                b = r[1]
                runs[side].append((a, b, z0, z1))
    best = None
    for p in runs.get(1, ()):
        for q in runs.get(-1, ()):
            a, b, z0, z1 = max(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), min(p[3], q[3])
            size = min(z1 - z0, (b - a) / ASPECT) + .01 * (b - a)
            if b - a >= .6 and z1 - z0 >= .3 and (best is None or size > best[0] + 1e-9):
                best = size, a, b, z0, z1
    if best is None:
        return []
    mid = (best[1] + best[2]) / 2
    at = min(tiles[1], key=lambda q: max(q[0] - mid, mid - q[1], 0.0))
    return [["side", *(round(v, 4) for v in best[1:]), *at[4:]]]


# ------------------------------------------------------------------------------------------- what goes where
SMALL = .36                                            # the height of the line's row by the name's
GRID = (14, 28)                                        # looks at the paint under a place: up, along


def _ground(n: dict, place) -> np.ndarray:
    """How light the paint is on a grid over the place."""
    from .paint import colours_at
    what, a0, a1, z0, z1 = place[:5]
    Z = z0 + (np.arange(GRID[0]) + .5) / GRID[0] * (z1 - z0)
    A = a0 + (np.arange(GRID[1]) + .5) / GRID[1] * (a1 - a0)
    zone, face = {"side": 1, "curtain": 1, "cab": 0, "rear": 2, "drum": 4}[what], (-1.0, 0.0, 0.0) if what == "rear" else (0.0, 1.0, 0.0)
    A, Z = (g.ravel() for g in np.meshgrid(A, Z))
    P = np.stack([np.full(len(A), n["back"]), A, Z] if what == "rear" else [A, np.full(len(A), 1.2), Z], 1)
    return (colours_at(n, P, zone=zone, cloth=what == "curtain", face=face) @ (.2126, .7152, .0722)).reshape(GRID)


def _fit(n, place, wide, high, inks, most) -> tuple | None:
    """The largest place for a block ``wide`` x ``high`` (metres, at size 1; at most ``most``) with an ink one can read there -> (size, along, up, ink)."""
    from .paint import light
    _w, a0, a1, z0, z1 = place[:5]
    size = min(most, (.80 if place[0] == "cab" else .84) * (a1 - a0) / wide, .86 * (z1 - z0) / high)
    L = _ground(n, place) + .05
    da, dz = (a1 - a0) / GRID[1], (z1 - z0) / GRID[0]
    own = [light(c) + .05 for c in inks]
    for n_try in range(14):                                     # first on paint of one colour, however small; then across a pattern
        even, size = n_try < 7, min(most, .84 * (a1 - a0) / wide, .86 * (z1 - z0) / high) if n_try == 7 else size
        w, h = min(GRID[1], int(np.ceil(size * wide / da)) + 1), min(GRID[0], int(np.ceil(size * high / dz)) + 1)
        best = None
        for i in range(GRID[0] - h + 1):
            for j in sorted({(GRID[1] - w) // 2, 0, GRID[1] - w}):
                G = L[i:i + h, j:j + w]
                if even and G.max() / G.min() > 1.5:
                    continue
                for k, c in enumerate(own):
                    apart = min(float((np.maximum(G, c) / np.minimum(G, c)).min()), 12.0)
                    if apart < 3.0:
                        continue
                    up, off = (i + h / 2) / GRID[0], abs((j + w / 2) / GRID[1] - .5)
                    score = -abs(up - .56) - 1.2 * off - .12 * k + .01 * apart
                    if best is None or score > best[0]:
                        best = (score, a0 + (j + w / 2) * da, z0 + (i + h / 2) * dz, inks[k])
        if best is not None:
            return size, *best[1:]
        size *= .82
    return None


def logo_rows(meta: dict) -> list:
    """Where the user's own logo can stand: [("side" | "cab" | "rear", side 1 / -1 / None, middle along, middle up, width, height, x of the rear end or the
    side's y, …)]: where the shape's maker thought of one, and where there turned out to be room."""
    on = {"body/": "side", "cab/": "cab"}
    rows = [(on[q[6].partition("/")[0] + "/"] if len(q) > 6 else "side", *q) for q in meta.get("logo", ())]
    round_ = any(q["on"] == "drum" for q in meta.get("spots", ()))     # (``spots.py``: a logo on a drum is laid round it)
    if not round_ and not any(q[0] in ("side", "curtain") for q in (*rows, *meta.get("places", ()))):      # nothing behind the cab to stick it on
        rows = [("side", *q[1:]) for q in rows]
    for what, a0, a1, z0, z1, x, *where in meta.get("places", ()):
        what = "side" if what == "curtain" else what
        if what == "drum":
            continue
        if what == "rear" or not any(q[0] == what for q in rows):
            rows += [(what, s, (a0 + a1) / 2, (z0 + z1) / 2, .8 * (a1 - a0), .6 * (z1 - z0), x if s is None else x or None, *where) for s in ((None,) if what == "rear" else (1, -1))]
    return rows


def logo_size(row, aspect: float, size: float) -> float:
    """How wide the logo is there (metres): ``size`` 1 = as large as suits the place."""
    _what, side, _x, _z, w, h, y = row[:7]
    return min(w, h * aspect) * (min(size, 1.25) if side is not None and y is not None or side is None else size)


def lay(n: dict, pt: dict, places, large: bool = False, old: bool = False, quiet: bool = False) -> None:
    """Write the letters into ``paint.numbers``' numbers:

    ``l0`` name on the sides (middle along x, height, the row's height in metres; 0 = none) · ``l1`` the line below it · ``l2`` name on the cab · ``l3`` name on the
    rear (its first number is y) · ``l4`` the line on the rear · ``l5`` 1 + the company's row, 1 = the second ink is a shade, 100 + x of the rear end · ``n0`` fleet number on
    the cab, ``n1`` on the rear · ``n2`` 1 + the number, how much a drum's name climbs to the rear, – · ``i1`` ink on the sides, ``i2`` on the cab, ``i4`` on the rear, ``i3`` second ink (``said``)."""
    row, number = row_of(str(pt.get("name", ""))), str(pt.get("number", ""))
    if not places or row < 0 and not number.isdigit():
        return
    from .paint import linear, said
    W, A = widths(), WIDE / NAME
    by = {}
    for p in places:
        by.setdefault("side" if p[0] in ("curtain", "drum") else p[0], tuple(p))
    given = [linear(pt["ink"])] if pt.get("ink") else []
    inks = given + ([linear(pt.get("c3") or "RAL 1015")] if old else []) + [tuple(n[k]) for k in ("c", "d") if any(n[k])] + [(.80, .80, .79), (.010, .011, .013)]
    rear = by.get("rear")
    n["back"], behind = (rear[5], 100.0 + rear[5]) if rear else (0.0, 0.0)
    if rear and n["p"][2] > .5:                                 # nothing over the warning bands
        rear = (*rear[:3], max(rear[3], 1.97), *rear[4:])
        rear = rear if rear[4] - rear[3] > .25 else None
    if row >= 0:
        w, h = W["name"][row]
        lw, _lh = W["line"][row]
        wide, below = max(w * A, lw * WIDE / LINE * SMALL), SMALL * 1.30
        tall = h + below
        used = None
        if "side" in by:
            room = by["side"][4] - by["side"][3]
            most = room * .9 / tall if large else min(.62, .12 + .26 * room) / h
            got = _fit(n, by["side"], wide, tall, inks, most)
            if got:
                s, x, z, used = got
                n["l0"], n["l1"] = (x, z + s * below / 2, s), (x, z - s * h / 2, s * SMALL)
                n["i1"] = said(used)
        if "cab" in by:
            got = _fit(n, by["cab"], w * A, h * (2.0 if number and not quiet else 1.0), inks, .26 / h if "side" in by else .4 / h)
            if got:
                n["l2"], n["i2"] = (got[1], got[2] + (got[0] * h * .5 if number and not quiet else 0), got[0]), said(got[3])
        if rear is not None:
            got = _fit(n, rear, wide, tall, ([used] if used is not None else []) + inks, .34 / h)
            if got:
                n["l3"], n["l4"] = (got[1], got[2] + got[0] * below / 2, got[0]), (got[1], got[2] - got[0] * h / 2, got[0] * SMALL)
                n["i4"] = said(got[3])
        n["l5"] = (row + 1.0, 1.0 if COMPANIES[row][2] == "old" else 0.0, behind)
        second = linear(pt["shade"]) if pt.get("shade") else (.010, .011, .013) if old else None
        if second is None:                                      # the sign beside the name: a colour of the paint that shows, else the ink
            at = by.get("side") or by.get("cab")
            G = float(np.median(_ground(n, at))) if at else .5
            second = next((c for c in (tuple(n["c"]), tuple(n["d"])) if any(c) and c != used and abs(np.log((_l(c) + .05) / (G + .05))) > .8), used or inks[-1])
        n["i3"] = said(second)
        if by.get("side", ("",))[0] == "drum":
            n["n2"] = (0.0, by["side"][5], 0.0)
    if number.isdigit() and int(number) < 100:
        n["l5"] = (*n["l5"][:2], behind)
        n["n2"] = (int(number) + 1.0, n["n2"][1], 0.0)
        H = W["digit"]
        many = len(str(int(number))) * DIGIT / NAME
        if "cab" in by and not quiet:
            have = n["l2"]
            place = by["cab"] if not have[2] else ("cab", by["cab"][1], by["cab"][2], by["cab"][3], have[1] - have[2] * .45)
            if place[4] - place[3] > .12:
                got = _fit(n, place, many, H, inks, .34 / H)
                if got:
                    n["n0"] = (got[1], got[2], got[0])
                    n["i2"] = n["i2"] if any(n["i2"]) else said(got[3])
        if rear is not None:
            top = n["l4"][1] - n["l4"][2] * .8 if n["l4"][2] else rear[4]
            place = ("rear", rear[1], rear[2], rear[3], top, rear[5])
            if top - rear[3] > .2:
                got = _fit(n, place, many, H, inks, .30 / H)
                if got:
                    n["n1"] = (got[1], got[2], got[0])
                    n["i4"] = n["i4"] if any(n["i4"]) else said(got[3])
    n.pop("back", None)


def _l(c) -> float:
    from .paint import light
    return light(c)
