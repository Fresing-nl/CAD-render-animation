"""Study 0755 prototype: a building of any kind from kind + region + seed (+ an outline from a map or a plot).

The result is ONE plain settings dict (JSON-ready) – never a mesh. Meshes are drawn from it at three levels
(``mesh.py``); the inside is an option added by ``inside.py``. Hand changes are kept as ``overrides`` (a path → the
value the user set) and are put back after every "Again", the way the owner's own house builder keeps its hand changes
by slot. What the user fixed before generating (``fixed``) is never drawn.

Streams (0635's number maker, one per rule group): size · storeys · roof · looks · fronts · extras. A new rule in one
group never moves the others of the same seed.

The dict::

    {"format": 1, "kind", "region", "use", "name",
     "outline": [[x, y], …] ccw, metres in the building's own frame (x along the main front),
     "holes": [[[x, y], …]],          inner yards (cw)
     "at": [x, y], "turn": degrees,  where the frame stands in the scene
     "storeys", "storey_h", "plinth", "eaves" (top of the walls above the ground), "attic": bool,
     "wall": thickness, "walls": look choice, "roof_mat", "frames", "door_colour",
     "roof": {"type": flat | gable | hip | mono, "pitch", "overhang", "parts": [{"rect", "ridge": "x" | "y"}]},
     "edges": [{"role": front | side | back | party, "bays": n, "lines": ["WDW", "WWW", …] ground first,
                "attic": "W" | ""}],
     "extras": {"chimneys": [[x, y]], "dormers": [{"edge", "at", "w"}], "annex": [{"rect", "storeys"}],
                "porch": edge index | None, "bay_windows": [{"edge", "bay"}], "balconies": bool},
     "inside": None | {…}  (inside.py),
     "overrides": {path: value},
     "generated": {"rules", "kind", "region", "seed", "fixed", "edited", "left_out", "dropped", "from"}}

Letters on a front, one per bay and storey: W window, D door, S shop window, R big door (barn, unit), B balcony door,
- blank. A slot is ``e<edge>/s<storey>/b<bay>`` (``s a`` = the attic line).
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import sys

import importlib.util as _ilu  # noqa: E402

_spec = _ilu.spec_from_file_location("rng0635", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                                             "0635", "proto", "rng.py"))
_rng0635 = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_rng0635)
Rng = _rng0635.Rng      # 0635's number maker (SplitMix64 + FNV-1a streams; G1 owns it) – read from its file, not copied

import geom as G  # noqa: E402
import kinds as K  # noqa: E402

FORMAT = 1
LETTERS = "WDSRB-"
DOOR_H = 2.3
NUMBERS = {"plinth", "eaves", "storey_h", "wall", "win/w", "win/h", "win/sill", "roof/pitch", "roof/overhang"}


class BuildingError(ValueError):
    """Something that cannot be built, in plain words."""


# ------------------------------------------------------------------------------------------------------------ helpers

def _pick(r: Rng, weights: dict):
    tot = sum(weights.values())
    u = r.u() * tot
    for k, w in weights.items():
        u -= w
        if u < 0:
            return k
    return next(iter(weights))


def _rng(seed, stream):
    return Rng(seed, stream)


def _between(r, pair):
    a, b = pair
    return round(a + (b - a) * r.u(), 2)


def _int_between(r, pair):
    a, b = pair
    return a + int(r.u() * (b - a + 1) - 1e-12) if b > a else a


def rect(w, d):
    return [(0.0, 0.0), (w, 0.0), (w, d), (0.0, d)]


# ------------------------------------------------------------------------------------------------------------ generate

def generate(kind: str, seed: int, region: str = "nl", outline=None, holes=(), fixed=None, front=None, party=None,
             overrides=None, source=None) -> dict:
    """A building's settings. ``outline`` in the building's own frame (any shape, ccw); without one the kind's size is
    drawn. ``front`` / ``party`` = edge indices (a map or a plot says which edges face the street / touch a
    neighbour). ``fixed`` = settings the user set before (``storeys``, ``roof``, ``width``, ``depth``, ``walls`` …)."""
    s = K.spec(region, kind)
    fixed = dict(fixed or {})
    left_out = []
    rs = _rng(seed, "size")
    if outline is None:
        w = fixed.get("width", _between(rs, s["width"]))
        d = fixed.get("depth", _between(rs, s["depth"]))
        outline = rect(w, d)
        front = [0] if front is None else front
    outline = G.clean(G.ccw(outline))
    holes = [G.clean(G.cw(h)) for h in holes]
    n = len(outline)
    if front is None:
        front = [max(range(n), key=lambda i: G.length((outline[i], outline[(i + 1) % n])))]
    party = set(party or [])

    # storeys and heights
    rh = _rng(seed, "storeys")
    storeys = fixed.get("storeys", _int_between(rh, s["storeys"]))
    if not isinstance(storeys, int) or isinstance(storeys, bool) or not 1 <= storeys <= 40:
        raise BuildingError(f"A building has 1 to 40 storeys, a whole number – not {storeys!r}.")
    storey_h = fixed.get("storey_h", _between(rh, s["storey_h"]))
    plinth = fixed.get("plinth", _between(rh, s["plinth"]))
    # the windows' sizes are drawn here (rules 2): the low eaves of a farm must clear the ground floor's door and windows
    rw = _rng(seed, "windows")
    win = {"w": _between(rw, s["win_w"]), "h": _between(rw, s["win_h"]), "sill": _between(rw, s["sill"])}
    # a window fits its storey with 0.25 m for the floor above (rules 3; the drawing clipped it before – breaker 2)
    win["h"] = round(min(win["h"], storey_h - 0.25 - win["sill"]), 2)
    if "eaves_low" in s and storeys == 1:
        eaves = _between(rh, s["eaves_low"])
        need = plinth + max(DOOR_H, win["sill"] + win["h"]) + 0.25
        if eaves < need:
            eaves = round(need, 2)        # a farm's long low eaves, but never lower than its door (breaker 11)
    else:
        eaves = round(plinth + storeys * storey_h, 2)

    # roof
    rr = _rng(seed, "roof")
    rtype = fixed.get("roof", _pick(rr, s["roofs"]))
    pitch = fixed.get("pitch", _between(rr, s["pitch"]))
    overhang = fixed.get("overhang", _between(rr, s["overhang"]))
    ridge_pref = fixed.get("ridge", _pick(rr, s["ridge"]))
    if rtype != "flat" and holes:
        left_out.append(f"a {rtype} roof over an inner yard: flat instead")
        rtype = "flat"
    if rtype != "flat" and not G.orthogonal(outline):
        left_out.append(f"a {rtype} roof needs right-angled corners: flat instead")
        rtype = "flat"
    parts = []
    if G.orthogonal(outline):
        fe = (outline[front[0]], outline[(front[0] + 1) % n])
        fdx, fdy = G.direction(fe)
        front_axis = "x" if abs(fdx) >= abs(fdy) else "y"
        for i, rc in enumerate(G.rectangles(outline, holes)):
            rw, rd = rc[2] - rc[0], rc[3] - rc[1]
            if i == 0:
                along = front_axis if ridge_pref == "along" else ("y" if front_axis == "x" else "x")
            else:
                along = "x" if rw >= rd else "y"     # wings: the ridge along the wing
            parts.append({"rect": [round(v, 3) for v in rc], "ridge": along})
    attic = bool(rtype in ("gable", "hip") and rr.u() < s["attic"]) if "attic" not in fixed else fixed["attic"]

    # looks
    rl = _rng(seed, "looks")
    walls = fixed.get("walls", _pick(rl, s["walls"]))
    roof_mat = fixed.get("roof_mat", "bitumen" if rtype == "flat" else _pick(rl, {k: v for k, v in s["roof_mat"].items()
                                                                                   if k != "bitumen"} or {"bitumen": 1}))
    frames = _pick(rl, {"frame_timber white": 5, "frame_timber cream": 2, "frame RAL 7016": 3}
                   if s["use"] == "home" else {"frame RAL 7016": 6, "frame RAL 9006": 3, "frame RAL 9010": 1})
    door_colour = _pick(rl, {"#2f4f3f": 3, "#1f2f4f": 3, "#6b1e1e": 2, "#2b2b2b": 2, "#d8d2c0": 1})

    # fronts
    rf = _rng(seed, "fronts")
    edges = []
    bay_target = _between(rf, s["bay"])
    door_done = False
    for i in range(n):
        e = (outline[i], outline[(i + 1) % n])
        L = G.length(e)
        role = "party" if i in party else ("front" if i in front else None)
        if role is None:
            nx, ny = G.outward(e)
            fx, fy = G.outward((outline[front[0]], outline[(front[0] + 1) % n]))
            role = "back" if nx * fx + ny * fy < -0.7 else "side"
        nb = max(0, int(round((L - 0.6) / bay_target))) if L >= 1.4 else 0
        if s.get("shopfront") and role == "front":
            nb = max(nb, 1)
        if role == "front" and L >= 4.0:
            nb = max(nb, 2)                     # a narrow front still has its door AND a window
        lines = []
        for st in range(storeys):
            row = []
            for b in range(nb):
                if role == "party":
                    row.append("-")
                elif role == "side" and (s.get("party") or 0) and rf.u() < 0.6:
                    row.append("-")             # the gable end of a row: few windows
                elif role == "side" and rf.u() < 0.35:
                    row.append("-")
                else:
                    row.append("W")
            lines.append(row)
        if nb and role == "front":
            g = lines[0]
            if s.get("shopfront"):
                for b in range(nb):
                    g[b] = "S"
                k = 0 if rf.u() < 0.5 else nb - 1
                if nb > 1:
                    g[k] = "D"                  # the door to the homes above
                door_done = True
            elif s.get("big_door"):
                k = _int_between(rf, (0, nb - 1))
                g[k] = "R"
                if nb > 2:
                    g[(k + 1) % nb] = "D"
                door_done = True
            elif s["use"] == "home" and kind == "flats":
                step = max(1, int(round(12.0 / max(0.1, L / nb))))
                for b in range(nb // 2 % step, nb, step):
                    g[b] = "D"
                door_done = True
            elif not door_done:
                if nb == 1:
                    k = 0
                elif s.get("party") == 2:
                    k = 0 if rf.u() < 0.5 else nb - 1    # beside the party wall, the stair behind it
                else:
                    k = nb // 2 if nb % 2 else (nb // 2 - (1 if rf.u() < 0.5 else 0))
                g[k] = "D"
                door_done = True
            if s.get("balcony") and rf.u() < s["balcony"]:
                for st in range(1, storeys):
                    for b in range(nb):
                        if lines[st][b] == "W" and b % 2 == 0:
                            lines[st][b] = "B"
        edges.append({"role": role, "bays": nb, "lines": ["".join(r) for r in lines], "attic": ""})
    if not door_done:                                   # no front got a door (all blank): the longest outer edge
        cand = [i for i, e in enumerate(edges) if e["role"] != "party" and e["bays"]]
        if cand:
            i = max(cand, key=lambda i: G.length((outline[i], outline[(i + 1) % n])))
            row = list(edges[i]["lines"][0])
            row[len(row) // 2] = "D"
            edges[i]["lines"][0] = "".join(row)
        else:
            left_out.append("no wall long enough for a door")
    # a window fits every bay that has one (breaker 4): the bay minus 0.3 m of wall
    for i, e in enumerate(edges):
        if e["bays"] and any(set(ln) & set("W") for ln in e["lines"]):
            bw = G.length((outline[i], outline[(i + 1) % n])) / e["bays"]
            win["w"] = round(min(win["w"], bw - 0.31), 3)
    # attic windows: in a gable end (an edge across the ridge) – the main part's
    if attic and parts:
        ridge = parts[0]["ridge"]
        for i, e in enumerate(edges):
            if e["role"] == "party":
                continue
            dx, dy = G.direction((outline[i], outline[(i + 1) % n]))
            across = (abs(dx) > abs(dy)) != (ridge == "x")
            if across and rtype == "gable" and G.length((outline[i], outline[(i + 1) % n])) > 4.0:
                e["attic"] = "W"

    # extras
    rx = _rng(seed, "extras")
    extras = {"chimneys": [], "dormers": [], "annex": [], "porch": None, "bay_windows": [], "balconies": False}
    if parts and rtype in ("gable", "hip") and rx.u() < s["chimney"]:
        x0, y0, x1, y1 = parts[0]["rect"]
        if parts[0]["ridge"] == "x":
            extras["chimneys"].append([round(x0 + (x1 - x0) * (0.2 + 0.6 * rx.u()), 2), round((y0 + y1) / 2, 2)])
        else:
            extras["chimneys"].append([round((x0 + x1) / 2, 2), round(y0 + (y1 - y0) * (0.2 + 0.6 * rx.u()), 2)])
    if attic and parts and rtype in ("gable", "hip") and rx.u() < s["dormer"]:
        i = front[0]
        L = G.length((outline[i], outline[(i + 1) % n]))
        if L > 4.0:
            w = round(min(L * 0.5, 1.6 + 1.4 * rx.u()), 2)
            extras["dormers"].append({"edge": i, "at": round(L / 2, 2), "w": w})
    if s["rear_ext"] and rx.u() < s["rear_ext"] and G.orthogonal(outline) and not holes:
        x0, y0, x1, y1 = G.bbox(outline)
        dep = round(2.4 + 1.2 * rx.u(), 2)
        fdx, fdy = G.direction((outline[front[0]], outline[(front[0] + 1) % n]))
        fnx, fny = G.outward((outline[front[0]], outline[(front[0] + 1) % n]))
        backs = [i for i in range(n) if abs(outline[i][1] - y1) < 1e-6 and abs(outline[(i + 1) % n][1] - y1) < 1e-6]
        if fny < -0.9 and backs:           # the front looks along -y: the annex goes behind, along +y (breaker 6)
            # only along the longest back wall: on an L the bounding box's back floats off the house (breaker round 2)
            i = max(backs, key=lambda k: G.length((outline[k], outline[(k + 1) % n])))
            ax0, ax1 = sorted((outline[i][0], outline[(i + 1) % n][0]))
            if ax1 - ax0 >= 2.5:
                extras["annex"].append({"rect": [ax0, y1, ax1, y1 + dep], "storeys": 1})
                if edges[i]["lines"]:      # that wall's ground floor opens into the annex (breaker 5)
                    edges[i]["lines"][0] = "-" * edges[i]["bays"]
        else:
            left_out.append("a rear extension: the front is not at the frame's front")
    if s["porch"] and rx.u() < s["porch"]:
        extras["porch"] = front[0]
    if s["bay_window"] and rx.u() < s["bay_window"]:
        fe = edges[front[0]]
        for b, ch in enumerate(fe["lines"][0] if fe["lines"] else ""):
            if ch == "W":
                extras["bay_windows"].append({"edge": front[0], "bay": b})
                break

    d = {"format": FORMAT, "kind": kind, "region": region, "use": s["use"], "name": f"{kind} {region} {seed}",
         "outline": [[round(x, 3), round(y, 3)] for x, y in outline],
         "holes": [[[round(x, 3), round(y, 3)] for x, y in h] for h in holes],
         "at": [0.0, 0.0], "turn": 0.0,
         "storeys": storeys, "storey_h": storey_h, "plinth": plinth, "eaves": eaves, "attic": attic,
         "wall": s["wall"], "walls": walls, "roof_mat": roof_mat, "frames": frames, "door_colour": door_colour,
         "win": win,
         "roof": {"type": rtype, "pitch": pitch, "overhang": overhang if rtype != "flat" else 0.0, "parts": parts},
         "edges": edges, "extras": extras, "inside": None, "overrides": {},
         "generated": {"rules": K.RULES, "kind": kind, "region": region, "seed": seed, "fixed": fixed,
                       "edited": False, "left_out": left_out, "dropped": [], "from": source or "seed",
                       "front": sorted(front), "party": sorted(party)}}
    return apply_overrides(d, overrides or {})


# ------------------------------------------------------------------------------------------------------ hand changes

def _set_path(d, path, value):
    """Paths: ``e<i>/s<storey|a>/b<bay>`` a letter; any other path names keys / list indices of the dict."""
    p = path.split("/")
    if len(p) == 3 and p[0].startswith("e") and p[1].startswith("s") and p[2].startswith("b"):
        i, st, b = int(p[0][1:]), p[1][1:], int(p[2][1:])
        if i >= len(d["edges"]):
            return False
        e = d["edges"][i]
        if st == "a":
            if value not in ("W", ""):
                return False
            e["attic"] = value
            return True
        st = int(st)
        if st >= len(e["lines"]) or b >= len(e["lines"][st]) or value not in LETTERS:
            return False
        row = list(e["lines"][st])
        row[b] = value
        e["lines"][st] = "".join(row)
        return True
    cur = d
    for k in p[:-1]:
        cur = cur[int(k)] if isinstance(cur, list) else cur.get(k)
        if cur is None:
            return False
    last = p[-1]
    if isinstance(cur, list):
        if int(last) >= len(cur):
            return False
        cur[int(last)] = value
    elif isinstance(cur, dict) and last in cur:
        cur[last] = value
    else:
        return False
    return True


def edit(d: dict, path: str, value) -> dict:
    """A change by hand: written into the settings AND kept as an override, so "Again" puts it back."""
    d = copy.deepcopy(d)
    if path == "storeys" and (not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 40):
        raise BuildingError(f"A building has 1 to 40 storeys, a whole number – not {value!r}.")
    if path in NUMBERS and (isinstance(value, bool) or not isinstance(value, (int, float))):
        raise BuildingError(f"'{path}' is a number – not {value!r}.")
    if not _set_path(d, path, value):
        raise BuildingError(f"There is no '{path}' in this building to change.")
    if path == "storeys":
        _restorey(d)
    d["overrides"][path] = value
    d["generated"]["edited"] = True
    return d


def _restorey(d):
    s = d["storeys"]
    for e in d["edges"]:
        lines = e["lines"]
        nb = e["bays"]
        while len(lines) < s:
            lines.append(lines[-1].replace("D", "W").replace("S", "W").replace("R", "W") if lines else "W" * nb)
        del lines[s:]
    d["eaves"] = round(d["plinth"] + s * d["storey_h"], 2)


def apply_overrides(d: dict, overrides: dict) -> dict:
    d = copy.deepcopy(d)
    dropped = []
    for path, value in overrides.items():
        ok = _set_path(d, path, value)
        if ok and path == "storeys":
            _restorey(d)
        if ok:
            d["overrides"][path] = value
        else:
            dropped.append(path)
    d["generated"]["dropped"] = dropped
    if overrides:
        d["generated"]["edited"] = bool(d["overrides"])
    return d


def again(d: dict, step: int = 1) -> dict:
    """The next seed with the same kind, outline (when it came from a map or a plot), fixed choices and hand changes."""
    g = d["generated"]
    src = g.get("from")
    keep_outline = src not in (None, "seed")
    front = [i for i, e in enumerate(d["edges"]) if e["role"] == "front"]
    party = g.get("party", [i for i, e in enumerate(d["edges"]) if e["role"] == "party"])
    nd = generate(g["kind"], g["seed"] + step, g["region"],
                  outline=d["outline"] if keep_outline else None,
                  holes=d["holes"] if keep_outline else (), fixed=g["fixed"],
                  front=front if keep_outline else None, party=party,
                  overrides=d["overrides"], source=src)
    nd["at"], nd["turn"] = d["at"], d["turn"]
    return nd


def fingerprint(d: dict) -> str:
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------------------ the map

def seed_of_place(points, salt="") -> int:
    """The same outline at the same place gives the same seed on every PC: the centre and area rounded to 0.1 m."""
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    a = abs(G.area(points))
    text = f"{round(cx, 1)}/{round(cy, 1)}/{round(a, 0)}/{salt}"
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


def _shared_edges(poly, others, tol=0.3):
    """Edges of poly that lie along an edge of another outline (a party wall), for at least half their length."""
    out = set()
    for i, e in enumerate(G.edges(poly)):
        L = G.length(e)
        if L < 0.5:
            continue
        d = G.direction(e)
        for o in others:
            for f in G.edges(o):
                fd = G.direction(f)
                if abs(d[0] * fd[1] - d[1] * fd[0]) > 0.05:
                    continue
                # distance of f's points from e's line, and the overlap along e
                nx, ny = -d[1], d[0]
                if max(abs((p[0] - e[0][0]) * nx + (p[1] - e[0][1]) * ny) for p in f) > tol:
                    continue
                t = sorted(((p[0] - e[0][0]) * d[0] + (p[1] - e[0][1]) * d[1]) for p in f)
                ov = min(L, t[1]) - max(0.0, t[0])
                if ov > 0.5 * L:
                    out.add(i)
    return out


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1e-12
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    q = (ax + t * dx, ay + t * dy)
    return math.dist(p, q), q


def from_map(points, tags=None, neighbours=(), roads=(), holes=(), region="nl", salt="") -> dict:
    """A map building → settings. ``points`` world metres (any outline), ``tags`` the map's words (``building``,
    ``building:levels``, ``height``, ``roof:shape``, ``shop`` …), ``neighbours`` the outlines next to it, ``roads``
    polylines. What the map does not know is drawn from the kind, and every value says where it came from."""
    tags = dict(tags or {})
    poly = G.clean(G.ccw(points))
    holes = [G.clean(G.cw(h)) for h in holes]
    came = {}
    a = abs(G.area(poly)) - sum(abs(G.area(h)) for h in holes)
    party = _shared_edges(poly, neighbours)
    # kind: the map's words first
    kind = None
    for want, k in K.MAP_WORDS:
        if all((tags.get(key) in vals) if vals else (key in tags) for key, vals in want.items()):
            kind = k
            break
    if kind:
        came["kind"] = "map words"
    else:
        x0, y0, x1, y1 = G.bbox(G.squared(poly, G.main_angle(poly)))
        w, d = sorted((x1 - x0, y1 - y0))
        if a > 600:
            kind = "industry"
        elif len(party) >= 2 or (len(party) == 1 and w < 7.0):
            kind = "row" if len(party) >= 2 else "semi"
        elif len(party) == 1:
            kind = "semi"
        elif a > 250:
            kind = "flats"
        elif a < 25:
            kind = "barn"          # a shed
        else:
            kind = "detached"
        came["kind"] = "guessed from size and neighbours"
    s = K.spec(region, kind)
    fixed = {}
    lv = tags.get("building:levels")
    h = tags.get("height")
    try:
        if lv is not None:
            fixed["storeys"] = max(1, int(round(float(lv))))
            came["storeys"] = "map levels"
        elif h is not None:
            fixed["storeys"] = max(1, int(round((float(str(h).split()[0]) - 1.5) / sum(s["storey_h"]) * 2)))
            came["storeys"] = "map height"
    except ValueError:
        pass
    if "storeys" not in fixed:
        came["storeys"] = "the kind's range"
    rs = tags.get("roof:shape")
    rmap = {"gabled": "gable", "hipped": "hip", "flat": "flat", "skillion": "mono", "half-hipped": "hip"}
    if rs in rmap:
        fixed["roof"] = rmap[rs]
        came["roof"] = "map roof shape"
    else:
        came["roof"] = "the kind's choice"
    # the frame: the outline's own main direction
    ang = G.main_angle(poly)
    c = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    local = G.squared(poly, ang)
    lholes = [G.squared(hh, ang) for hh in holes]
    x0, y0, _, _ = G.bbox(local)
    local = [(round(x - x0, 3), round(y - y0, 3)) for x, y in local]
    lholes = [[(round(x - x0, 3), round(y - y0, 3)) for x, y in hh] for hh in lholes]
    # party walls and fronts on the squared outline turned back to the world (snapping may drop a corner)
    poly = [(x + x0, y + y0) for x, y in local]
    poly = G.rotate(poly, ang)
    party = _shared_edges(poly, neighbours)
    # fronts: edges whose middle looks at the nearest road within 40 m
    front = []
    best = None
    for i, e in enumerate(G.edges(poly)):
        if i in party or G.length(e) < 2.0:
            continue
        m = ((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2)
        nrm = G.outward(e)
        for road in roads:
            for j in range(len(road) - 1):
                dist, q = _seg_dist(m, road[j], road[j + 1])
                v = (q[0] - m[0], q[1] - m[1])
                facing = (v[0] * nrm[0] + v[1] * nrm[1]) / (math.hypot(*v) or 1)
                if dist < 40 and facing > 0.7:
                    score = dist - 2 * G.length(e)
                    if best is None or score < best[0]:
                        best = (score, i)
    if best:
        front = [best[1]]
        came["front"] = "faces the nearest road"
    else:
        came["front"] = "no road near: the longest free wall"
    seed = seed_of_place(poly, salt)
    d = generate(kind, seed, region, outline=local, holes=lholes, fixed=fixed, front=front or None,
                 party=sorted(party), source="map")
    d["at"] = [round(c[0], 3), round(c[1], 3)]
    d["turn"] = round(math.degrees(ang), 3)
    # the frame's origin: the local outline's (0, 0) sits at the world point of rotate(x0, y0)
    ox, oy = G.rotate([(x0, y0)], ang)[0]
    d["at"] = [round(ox, 3), round(oy, 3)]
    d["generated"]["came"] = came
    d["generated"]["tags"] = tags
    return d


# ------------------------------------------------------------------------------------------------- plots on a road

def _overlap(a, b) -> bool:
    """Two outlines share area (not only an edge): a corner of one well inside the other, or edges that cross."""
    def shrink(p, by=0.05):
        cx = sum(q[0] for q in p) / len(p)
        cy = sum(q[1] for q in p) / len(p)
        return [(x + (cx - x) * by / max(1e-9, math.dist((x, y), (cx, cy))), y + (cy - y) * by /
                 max(1e-9, math.dist((x, y), (cx, cy)))) for x, y in p]
    a2, b2 = shrink(a), shrink(b)
    ax0, ay0, ax1, ay1 = G.bbox(a2)
    bx0, by0, bx1, by1 = G.bbox(b2)
    if ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0:
        return False
    if any(G.inside(p, b2) for p in a2) or any(G.inside(p, a2) for p in b2):
        return True
    for p, q in G.edges(a2):
        for r, t in G.edges(b2):
            if _cross(p, q, r, t):
                return True
    return False


def _cross(p, q, r, t) -> bool:
    def o(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (o(p, q, r) > 0) != (o(p, q, t) > 0) and (o(r, t, p) > 0) != (o(r, t, q) > 0)


def _clashes(poly, others, roads, half) -> bool:
    if any(_overlap(poly, o) for o in others):
        return True
    for rd in roads:
        for j in range(len(rd) - 1):
            for p in poly:
                if _seg_dist(p, rd[j], rd[j + 1])[0] < half - 0.05:
                    return True
            for p, q in G.edges(poly):
                m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                if _seg_dist(m, rd[j], rd[j + 1])[0] < half - 0.05:
                    return True
    return False


def street(road, side: int = 1, region: str = "nl", mix=None, seed: int = 1, start: float = 5.0, taken=(),
           others=()) -> list:
    """Plots along a road's centre line (a polyline, 0629's path made straight pieces), one side (+1 left, −1 right),
    filled with buildings of the mix (kind → weight). Rows and semis come in their groups. Same road + seed → same
    street."""
    mix = mix or {"row": 4, "semi": 2, "detached": 1}
    r = Rng(seed, "street")
    # length along the road
    segs = []
    tot = 0.0
    for j in range(len(road) - 1):
        L = math.dist(road[j], road[j + 1])
        segs.append((tot, road[j], road[j + 1], L))
        tot += L

    def at(t):
        for t0, a, b, L in segs:
            if t <= t0 + L or (t0, a, b, L) == segs[-1]:
                u = (t - t0) / L if L else 0
                dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                return (a[0] + dx * (t - t0), a[1] + dy * (t - t0)), (dx, dy)
        return road[-1], (1.0, 0.0)

    out = []
    skipped = 0
    taken = list(taken)       # buildings already there (the other side of the road, earlier streets)
    t = start
    house_no = 0
    road_half = 3.0
    while True:
        kind = _pick(r, mix)
        s = K.spec(region, kind)
        g = s.get("group", 1)
        count = _int_between(r, g) if isinstance(g, tuple) else g
        gseed = seed * 1000 + house_no
        rg = Rng(gseed, "group")
        w = _between(rg, s["width"])
        d = _between(rg, s["depth"])
        setback = _between(rg, s["setback"])
        storeys = _int_between(rg, s["storeys"])
        roof = _pick(rg, s["roofs"])
        walls = _pick(rg, s["walls"])
        # one design for the whole group (breaker 10): pitch, storey height, plinth, ridge, overhang, roof tiles
        pitch = round(_between(rg, s["pitch"]), 1)
        storey_h = _between(rg, s["storey_h"])
        plinth = _between(rg, s["plinth"])
        ridge = "along" if count > 1 else _pick(rg, s["ridge"])
        overhang = _between(rg, s["overhang"])
        roof_mat = "bitumen" if roof == "flat" else _pick(rg, {k: v for k, v in s["roof_mat"].items()
                                                               if k != "bitumen"} or {"bitumen": 1})
        need = count * w
        if t + need > tot - 2.0:
            break
        group = []
        for k in range(count):
            mid = t + w * (k + 0.5)
            (px, py), (dx, dy) = at(mid)
            nx, ny = (-dy * side, dx * side)
            base = (px + nx * (road_half + setback), py + ny * (road_half + setback))
            ang = math.atan2(dy, dx) if side > 0 else math.atan2(-dy, -dx)
            party = []
            if count > 1:
                # the house before it along the road is on its left (x = 0, edge 3) on side +1; the plot is turned
                # half round on side -1, so there it is on its right (edge 1) (breaker 8)
                before, after = (3, 1) if side > 0 else (1, 3)
                if k > 0:
                    party.append(before)
                if k < count - 1:
                    party.append(after)
            fixed = {"width": w, "depth": d, "storeys": storeys, "roof": roof, "walls": walls, "pitch": pitch,
                     "storey_h": storey_h, "plinth": plinth, "ridge": ridge, "overhang": overhang, "roof_mat": roof_mat}
            b = generate(kind, gseed * 100 + k, region, outline=rect(w, d), front=[0], party=party,
                         fixed=fixed, source="plot")
            # mirror every second house of a row: its door to the other party wall (pairs, as built)
            if count > 1 and k % 2 == 1:
                fe = b["edges"][0]
                fe["lines"] = [ln[::-1] for ln in fe["lines"]]
            # the plot's front-left corner in the world
            ox = base[0] - math.cos(ang) * w / 2
            oy = base[1] - math.sin(ang) * w / 2
            b["at"] = [round(ox, 3), round(oy, 3)]
            b["turn"] = round(math.degrees(ang), 3)
            b["generated"]["plot"] = {"road_t": round(mid, 2), "side": side, "group": house_no, "in_group": k}
            group.append(b)
        # a group that would stand on another building or on a road is left out whole (breaker 9: a bend)
        # (road: no corner inside the road and pavement, ``road_half`` from the centre – shops stand right on it,
        # breaker round 2; the group's own houses against each other too – a terrace bent round a curve)
        placed = [world_outline(o) for o in out + taken]
        if any(_clashes(world_outline(b), placed + [world_outline(q) for q in group[:k]], [road] + list(others),
                        road_half) for k, b in enumerate(group)):
            skipped += 1
        else:
            out += group
        t += need + (_between(rg, s["gap"]) if s["gap"][1] > 0 else 0.0) + (1.0 if count > 1 else 0.0)
        house_no += 1
    _blank_close_sides(out + taken)
    return out


def _blank_close_sides(bs, near=2.0):
    """No windows in a side wall that has another building within ``near`` m (NL civil code 5:50 keeps windows 2 m
    from the boundary unless the neighbour agrees – from memory, to check; it also stops windows looking into the
    house next door: breaker 7 / 20)."""
    wo = [world_outline(b) for b in bs]
    for k, b in enumerate(bs):
        w = wo[k]
        others = [o for j, o in enumerate(wo) if j != k]
        for i, e in enumerate(b["edges"]):
            if e["role"] != "side" or not e["bays"]:
                continue
            a, c = w[i], w[(i + 1) % len(w)]
            nx, ny = G.outward((a, c))
            close = False
            for f in (0.1, 0.5, 0.9):
                for dist in (0.3, 1.0, near):
                    p = (a[0] + (c[0] - a[0]) * f + nx * dist, a[1] + (c[1] - a[1]) * f + ny * dist)
                    if any(G.inside(p, o) for o in others):
                        close = True
            if close:
                e["lines"] = ["-" * e["bays"] for _ in e["lines"]]
                e["attic"] = ""


def world_outline(d: dict):
    ang = math.radians(d["turn"])
    pts = G.rotate([tuple(p) for p in d["outline"]], ang)
    return [(x + d["at"][0], y + d["at"][1]) for x, y in pts]
