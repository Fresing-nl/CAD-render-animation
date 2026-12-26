"""Study 0635 prototype: a generated workshop changed afterwards – the same edits the Workshop tab (0620) makes.

A generated workshop is the same settings dict as one drawn by hand, so every edit works on it. What the generator
wrote as a RULE (columns on the bay grid, lamps by spacing, the crane on a runway along its room, gutters and
downpipes) follows the edit by itself; what it wrote as a PLACED thing (a door, a workbench) stays where it stands, and
the checks say so in a plain sentence when it no longer fits.

The first edit by hand marks the dict (``generated.edited``): "Again" would throw the hand work away, so the tab asks
first.
"""

from __future__ import annotations

import copy
import math

import checks as C
import workshop_gen as G


def _mark(d: dict) -> None:
    d["generated"]["edited"] = True


def _wall(d: dict, a: str, b: str) -> dict:
    for w in d["walls"]:
        if {w["a"], w["b"]} == {a, b}:
            return w
    raise KeyError(f"no wall {a}-{b}")


def _world(d: dict, o: dict):
    (ax, ay), (bx, by) = d["nodes"][o["wall"][0]], d["nodes"][o["wall"][1]]
    ln = math.hypot(bx - ax, by - ay)
    return ax + (bx - ax) * o["at"] / ln, ay + (by - ay) * o["at"] / ln


def move_nodes(d: dict, moves: dict, openings: str = "stay") -> dict:
    """Move corners: ``moves`` = {"A": (dx, dy), …}. Returns a new dict.

    ``openings="stay"``: a door or window on a wall that got longer or shorter stays where it stood in the world (its
    distance along the wall is worked out again); ``"ride"``: it keeps its distance from the wall's first corner
    (0571's rule as it stands).
    """
    out = copy.deepcopy(d)
    before = {id(o): _world(d, o) for o in d["openings"]}
    was = [_world(d, o) for o in d["openings"]]
    for k, (dx, dy) in moves.items():
        x, y = out["nodes"][k]
        out["nodes"][k] = [G.r3(x + dx), G.r3(y + dy)]
    if openings == "stay":
        for o, (px, py) in zip(out["openings"], was):
            (ax, ay), (bx, by) = out["nodes"][o["wall"][0]], out["nodes"][o["wall"][1]]
            ln = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / ln, (by - ay) / ln
            moved_with_wall = all(k in moves for k in o["wall"])
            if not moved_with_wall:
                o["at"] = G.r3((px - ax) * ux + (py - ay) * uy)
    del before
    _mark(out)
    return out


def move_wall(d: dict, a: str, b: str, dist: float, openings: str = "stay") -> dict:
    """Push the wall a–b ``dist`` metres outwards (to its right seen from a to b; walls run anticlockwise round a
    room, so that is away from the room)."""
    (ax, ay), (bx, by) = d["nodes"][a], d["nodes"][b]
    ln = math.hypot(bx - ax, by - ay)
    nx, ny = (by - ay) / ln, -(bx - ax) / ln
    return move_nodes(d, {a: (nx * dist, ny * dist), b: (nx * dist, ny * dist)}, openings)


def add_opening(d: dict, a: str, b: str, at: float, width: float, height: float, sill: float = 0.0,
                kind: str = "roller") -> dict:
    out = copy.deepcopy(d)
    w = _wall(out, a, b)
    out["openings"].append({"wall": [w["a"], w["b"]], "at": G.r3(at), "width": width, "height": height,
                            "sill": sill, "kind": kind})
    _mark(out)
    return out


def set_room(d: dict, room: str, **kw) -> dict:
    """Change a room's own settings (eaves, roof, pitch, roof_lights, floor …)."""
    out = copy.deepcopy(d)
    for r in out["rooms"]:
        if r["name"] == room:
            r.update(kw)
    _mark(out)
    return out


def free_bay_spot(d: dict, a: str, b: str, width: float, near: float | None = None) -> float | None:
    """Where a door of this width fits on wall a–b: between two frame columns, clear of the other openings – the
    tab's "snap to the free bay". ``near`` = the wanted distance along the wall."""
    w = _wall(d, a, b)
    (ax, ay), (bx, by) = d["nodes"][w["a"]], d["nodes"][w["b"]]
    ln = math.hypot(bx - ax, by - ay)
    dv = G.derive(d)
    ux, uy = (bx - ax) / ln, (by - ay) / ln
    blocked = []
    for (cx, cy, s, _h, _room) in dv["columns"]:
        along = (cx - ax) * ux + (cy - ay) * uy
        off = abs(-(cx - ax) * uy + (cy - ay) * ux)
        if off < 0.6 and -0.5 < along < ln + 0.5:
            blocked.append((along - s / 2 - 0.15, along + s / 2 + 0.15))
    for o in d["openings"]:
        if set(o["wall"]) == {a, b}:
            at = o["at"] if o["wall"][0] == w["a"] else ln - o["at"]
            blocked.append((at - o["width"] / 2 - G.GAP, at + o["width"] / 2 + G.GAP))
    best = None
    x = G.END_GAP + width / 2
    while x <= ln - G.END_GAP - width / 2 + 1e-9:
        if all(x + width / 2 <= lo or x - width / 2 >= hi for lo, hi in blocked):
            if best is None or abs(x - (near if near is not None else ln / 2)) < abs(best - (near or ln / 2)):
                best = x
        x += 0.25
    return None if best is None else G.r3(best)


def diff(a, b, path="") -> list:
    """The settings that differ, as (path, before, after)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            out += diff(a.get(k), b.get(k), f"{path}.{k}" if path else str(k))
    elif isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            out += diff(a[i] if i < len(a) else None, b[i] if i < len(b) else None, f"{path}[{i}]")
    elif a != b:
        out.append((path, a, b))
    return out


def counts(d: dict) -> dict:
    dv = G.derive(d)
    cr = dv["cranes"][0] if dv["cranes"] else None
    return {"columns": len(dv["columns"]), "lamps": len(dv["lamps"]),
            "runway_m": round(cr["x1"] - cr["x0"], 2) if cr else 0.0,
            "frames": len(dv["frames"].get(d["rooms"][0]["name"], [])),
            "openings": len(d["openings"]), "things": len(d["things"]), "problems": len(C.problems(d))}
