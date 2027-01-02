"""A scale model for a 3D printer (task 0871): the whole way from the machine's parts to the files. No Blender.

``blender/print_model.py`` writes a job (``job.json`` + ``meshes.npz``: parts, places, groups, joints, settings) and
starts this file as a program of its own (``main``), which says how far it is as JSON lines and writes the files; Cancel
stops the program. The steps:

1. ``wanted`` – bolts and crumbs under the set size go, each named;
2. ``print_solid.shape`` – every different part once as closed solids no thinner than the printer's wall;
3. ``joints`` – the ticked joints rebuilt so that they work in the print (``print_joints``); one that cannot is fused in
   the pose shown and named with the scale at which it would work;
4. ``print_pieces.build`` – the pieces, their pockets, cuts and dowels;
5. the joints are turned through their whole range once more, now with the **finished pieces**; ``stands`` = does it
   tip over with its booms out or down;
6. every piece laid down and put on the beds, written as 3MF + STL, read back and checked, and the picture sheet.

Sizes: mm on the print; the job's places are metres of the real machine.
"""

from __future__ import annotations

import dataclasses
import json
import math
import os
import re
import sys
import time
from dataclasses import dataclass

import numpy as np

if __package__ in (None, ""):                                  # started as a program: the package round it by its path
    sys.path[0] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    __package__ = "core"

from . import print_files as files                              # noqa: E402
from . import print_fit as pf                                   # noqa: E402
from . import print_joints as pj                                # noqa: E402
from . import print_pieces as pp                                # noqa: E402
from . import print_set                                         # noqa: E402
from .print_solid import Rules, _mf, as_mesh, box_of, shape, solid, union  # noqa: E402

SCALES = (50, 100, 150, 200)
JOB, MESHES, LIST = "job.json", "meshes.npz", print_set.LIST


# ---- printers ------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Printer:
    """What a printer can do, from its maker's published numbers (the links are in tasks/0871's report)."""

    name: str
    space: tuple                     # x, y, z mm
    wall: float                      # nothing thinner
    hole: float                      # holes under this are closed
    fit: float                       # glued pieces: room round them
    gap: float                       # joints: before the gap test says better
    kind: str                        # FILAMENT, RESIN, POWDER
    keep_off: tuple = ()             # corners of the bed the maker keeps free (x0, y0, x1, y1)
    say: str = ""


PRINTERS = {
    "H2S": Printer("Bambu Lab H2S, 0.4 mm nozzle", (340.0, 320.0, 340.0), 0.8, 1.0, 0.2, 0.2, "FILAMENT",
                   ((172.0, 302.0, 233.0, 322.0),), "340 × 320 × 340 mm, one nozzle"),
    "H2S_FINE": Printer("Bambu Lab H2S, 0.2 mm nozzle", (340.0, 320.0, 340.0), 0.4, 0.6, 0.15, 0.2, "FILAMENT",
                        ((172.0, 302.0, 233.0, 322.0),), "the same printer with the fine nozzle: for small parts, slower"),
    "FILAMENT": Printer("Filament printer, 0.4 mm nozzle", (220.0, 220.0, 250.0), 0.8, 1.0, 0.2, 0.25, "FILAMENT", (),
                        "a common size; set the build space of yours with Own numbers"),
    "RESIN": Printer("Resin printer", (200.0, 125.0, 210.0), 0.4, 0.5, 0.15, 0.25, "RESIN", (),
                     "fine detail, brittle: thin eyes break sooner"),
    "POWDER": Printer("Powder (SLS / MJF), from a print service", (300.0, 300.0, 300.0), 0.8, 1.0, 0.25, 0.4, "POWDER",
                      (), "strong nylon, no supports"),
}
ROOM_ON_BED = {"FILAMENT": 13.0}                                # the skirt runs 6 mm out, supports 5–6 (PrusaSlicer 2.7.2); else 3
DENSITY = {"FILAMENT": (1.24, "PLA"), "RESIN": (1.15, "resin"), "POWDER": (1.01, "PA 12")}

DEFAULTS = {
    "ratio": 100.0, "printer": "H2S", "space": None, "keep_off": None, "wall": None, "hole": None, "small": 2.0,
    "fit": None, "gap": None, "pin": "SCREW", "how": pp.GROUP, "name": "Model",
    "base": False, "letters": "RAISED", "ground": False, "trench": 20.0, "strip": True, "infill": 15.0,
    "room": None,                                               # mm between the pieces on a bed and to its edge (ROOM_ON_BED)
    "two": False, "swap": (),                                   # two colours at a time; the colours that go to the other one
    "inside": True,                                             # leave out what is hidden inside
}


def settings(given: dict) -> dict:
    """The choices, with the printer's own numbers where nothing was typed."""
    s = {**DEFAULTS, **{k: v for k, v in given.items() if v is not None}}
    p = PRINTERS.get(s["printer"], PRINTERS["H2S"])
    for k in ("space", "wall", "hole", "fit", "gap"):
        if s[k] is None:
            s[k] = getattr(p, k)
    if s["keep_off"] is None:
        s["keep_off"] = p.keep_off
    if not (float(s["ratio"]) > 0 and min(float(x) for x in s["space"]) >= 20.0):
        raise ValueError("the scale must be more than 0 and the build space at least 20 mm each way")
    s["gap"], s["fit"] = max(0.05, float(s["gap"])), max(0.05, float(s["fit"]))
    s["name"] = files.clean(s["name"]) or "Model"
    s["kind"] = s.get("kind") or p.kind
    if s["room"] is None:
        s["room"] = ROOM_ON_BED.get(s["kind"], 3.0)
    s["printer_name"] = s.get("printer_name") or p.name
    return s


# ---- before anything is made ---------------------------------------------------------------------------------------

def mean_thickness(V, T) -> float:
    """2 x volume / surface: a plate's own thickness, a round bar's radius. 0 = no volume (a sheet). Units as given."""
    if not len(T):
        return 0.0
    P = np.asarray(V, float)[np.asarray(T)]
    P = P - P.reshape(-1, 3).mean(0)
    c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(c, axis=1).sum() / 2
    vol = abs(np.einsum("ij,ij->", P[:, 0], np.cross(P[:, 1], P[:, 2])) / 6.0)
    return 0.0 if area <= 0 else 2.0 * vol / area


def round_scale(r: float) -> int:
    """The next round scale at which something that needs 1 : r works (a bigger model = a smaller number)."""
    for n in (200, 175, 150, 125, 100, 90, 80, 75, 70, 60, 50, 40, 35, 30, 25, 20, 15, 12, 10, 8, 6, 5, 4, 3, 2, 1):
        if n <= r + 1e-9:
            return n
    return 1


def size_words(size_m, ratio: float) -> str:
    s = [x * 1000.0 / ratio for x in size_m]
    return f"{s[0]:.0f} × {s[1]:.0f} × {s[2]:.0f} mm on the print (the machine: {size_m[0]:.1f} × {size_m[1]:.1f} × {size_m[2]:.1f} m)"


# ---- 1: what goes in -----------------------------------------------------------------------------------------------

def sides(box, at) -> np.ndarray:
    """A copy's own three sides (m), smallest first: its mesh's box at the size this copy has."""
    return np.sort(np.asarray(box, float) * np.linalg.norm(np.asarray(at, float)[:3, :3], axis=0))


def crumb(size, bolt: bool, k: float, wall: float, small: float) -> bool:
    """Is a copy of this ``size`` (``sides``, m) left out as too small? The window before Make asks the same (task 0949a)."""
    return bool(size[1] * k < small if bolt else size[2] * k < max(small, wall))


def wanted(parts: list, boxes: list, k: float, st: dict, notes=None) -> tuple:
    """(rows of the parts that go in, [(name, how many)] of the ones too small). ``boxes``: a mesh's size (m)."""
    keep, out, reasons = [], {}, {}
    for i, p in enumerate(parts):
        if crumb(sides(boxes[p["mesh"]], p["at"]), p.get("bolt"), k, st["wall"], st["small"]):
            out[p["name"]] = out.get(p["name"], 0) + 1
            wall = not p.get("bolt") and st["wall"] > st["small"]
            key = p["name"], wall
            reasons[key] = reasons.get(key, 0) + 1
        else:
            keep.append(i)
    if notes is not None:
        for (name, wall), n in sorted(reasons.items(), key=lambda e: -e[1]):
            limit = f"the minimum wall of {st['wall']:g}" if wall else f"{st['small']:g}"
            notes.append(("small", name, f"{n} × {name}: smaller than {limit} mm on the print, left out"))
    return keep, sorted(out.items(), key=lambda e: -e[1])


def level(parts: list) -> list:
    """Gives every part with a ``path`` (the sub-assemblies above it in its body, outermost first) its ``assembly``: the
    first level where the body's tree branches – a machine packed in three wrappers is not one piece."""
    out = [dict(p) for p in parts]
    by: dict = {}
    for p in out:
        if p.get("path") is not None:
            by.setdefault(int(p.get("body", 0)), []).append(p)
    for ps in by.values():
        n = 0
        while all(len(p["path"]) > n for p in ps) and len({p["path"][n] for p in ps}) == 1:
            n += 1
        above = ps[0]["path"][n - 1] if n else None
        for p in ps:
            p["assembly"] = p["path"][n] if len(p["path"]) > n else above or p.get("assembly") or "Model"
    return out


def unseen(parts: list, meshes: list, joints: list) -> set:
    """The rows no outside air reaches. What slides stays (a telescope's inner section is hidden while it is in), and a
    body nobody sees stays too: its joint needs it."""
    from .hidden_inside import hidden_parts
    got = set(hidden_parts({i: (np.asarray(V, float), np.asarray(T)) for i, (V, T) in enumerate(meshes)},
                           [(p["mesh"], np.asarray(p["at"], float)) for p in parts], reach=1).hidden)
    slides = {int(j["child"]) for j in joints if j["kind"] == "SLIDE"}
    seen = {int(p.get("body", 0)) for i, p in enumerate(parts) if i not in got}
    return {i for i in got if int(parts[i].get("body", 0)) in seen - slides}


# ---- 2: closed solids ----------------------------------------------------------------------------------------------

class Shapes:
    """Every different mesh once, at the print's size; a part's place then only turns and moves it."""

    def __init__(self, meshes, k: float, rules: Rules):
        self.meshes, self.k, self.rules = meshes, k, rules
        self.made: dict = {}
        self.joints: dict = {}                                 # ``pj.make``'s memory: every joint once, over all rounds

    def get(self, mesh: int, M) -> tuple:
        """(the solid at its place, the Shape)."""
        M = np.asarray(M, float)
        s = np.linalg.norm(M[:3, :3], axis=0)
        s = np.where(s < 1e-12, 1.0, s)
        key = (mesh, *np.round(s, 5))
        if key not in self.made:
            V, T = self.meshes[mesh]
            sh = shape(np.asarray(V, float) * (s * self.k), T, self.rules, 1e-5)
            self.made[key] = (union(sh.bodies), sh)
        solid, sh = self.made[key]
        if solid.is_empty():
            return solid, sh
        R = np.eye(4)
        R[:3, :3] = M[:3, :3] / s
        u, _s, vt = np.linalg.svd(R[:3, :3])                    # float32 places: a clean turn (or mirror)
        if np.abs(u @ vt - R[:3, :3]).max() < 1e-3:
            R[:3, :3] = u @ vt
        R[:3, 3] = M[:3, 3] * self.k
        return pj.moved(solid, R), sh


# ---- 3: the joints -------------------------------------------------------------------------------------------------

FREE = math.radians(45)                                         # a hinge without limits in the app: this far each way


def link_of(j: dict, k: float) -> pj.Link:
    f = 1.0 if j["kind"] == "TURN" else k
    lo, hi, style = j.get("lo"), j.get("hi"), j.get("style", "AUTO")
    if (lo is None) != (hi is None):                            # one limit only: the other side as without limits
        far = FREE if j["kind"] == "TURN" else 20.0 / k
        lo, hi = (min(-far, hi) if j["kind"] == "TURN" else min(0.0, hi) if hi > 0 else hi - far, hi) if lo is None \
            else (lo, max(far, lo) if j["kind"] == "TURN" else max(lo + far, 0.0))
    up = abs(j["axis"][2]) > 0.8 * float(np.linalg.norm(j["axis"]))
    if j["kind"] == "TURN" and lo is None and (style in ("HINGE", "LOOSE") or j.get("part_turn") and not up):
        lo, hi, style = -FREE, FREE, "HINGE" if style == "AUTO" else style    # a boom without limits (task 1010: only when a full
    #                                                                       turn was tried first and there is no way for it)
    if j["kind"] == "SLIDE" and lo is None and style != "THREAD":
        lo, hi = 0.0, 20.0 / k
    if lo is not None and lo > hi:
        lo, hi = hi, lo
    return pj.Link(j["name"], j["kind"], tuple(np.asarray(j["origin"], float) * k), tuple(j["axis"]), j["parent"],
                   j["child"], None if lo is None else lo * f, None if hi is None else hi * f, style, j.get("side", 0.0), j.get("thicken", False))


def _pass_box(link: pj.Link, C, room: float) -> tuple:
    """The box everything the moving side passes lies in."""
    a, b = box_of(C)
    cor = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
    if link.kind == "SLIDE":
        d = np.asarray(link.axis, float) / np.linalg.norm(link.axis)
        out = float(np.ptp(cor @ d)) + 10.0 if room > 2.0 else 0.0       # its way in goes past the end, on a long rail too
        cor = np.concatenate([cor + d * v for v in ((link.lo or 0.0) - out, (link.hi or 0.0) + out)])
        return cor.min(0) - room, cor.max(0) + room
    M = pj.frame(link.origin, link.axis)
    q = (cor - M[:3, 3]) @ M[:3, :3]
    r = np.linalg.norm(q[:, :2], axis=1).max()
    ring = np.array([[r * math.cos(t), r * math.sin(t), z] for t in np.linspace(0, 2 * math.pi, 25)
                     for z in (q[:, 2].min(), q[:, 2].max())]) @ M[:3, :3].T + M[:3, 3]
    return ring.min(0) - room, ring.max(0) + room


def through_empty(links: list, has: set) -> list:
    """Two turning joints on top of each other with nothing between them (a ball drawn as two hinges) are one loose
    joint: the wider one with the other's play to the side."""
    links = list(links)
    again = True
    while again:
        again = False
        for a in links:
            up = [b for b in links if b.parent == a.child]
            if a.child in has or len(up) != 1 or a.kind != "TURN" or up[0].kind != "TURN":
                continue
            b = up[0]
            wa, wb = ((x.hi - x.lo) if x.lo is not None and x.hi is not None else 9.0 for x in (a, b))
            main, other = (a, b) if wa >= wb else (b, a)
            w = min(math.radians(6), max(abs(other.lo or 0.0), abs(other.hi or 0.0)))
            links = [q for q in links if q is not a and q is not b]
            links.append(pj.Link(main.name, "TURN", main.origin, main.axis, a.parent, b.child, main.lo, main.hi, "LOOSE", w))
            again = True
            break
    return links


def rocks(link: pj.Link, C, ground: float, tall: float) -> bool:
    """Does this moving part stand on the ground under its own axis (a track set)? Then it is a loose one."""
    a, b = box_of(C)
    d = np.asarray(link.axis, float) / np.linalg.norm(link.axis)
    if link.kind != "TURN" or abs(d[2]) > 0.3 or a[2] > ground + 0.02 * tall or link.lo is None or link.hi is None:
        return False
    if link.hi - link.lo > math.radians(80):
        return False
    along = np.cross(d, (0, 0, 1.0))
    along /= np.linalg.norm(along)
    cor = np.array([[x, y, 0] for x in (a[0], b[0]) for y in (a[1], b[1])]) @ along
    o = np.asarray(link.origin, float) @ along
    return cor.min() + 0.2 * np.ptp(cor) < o < cor.max() - 0.2 * np.ptp(cor)


def is_pin(m, link: pj.Link, most: float = 3.2) -> bool:
    """A round bar on the joint's own axis: the CAD's pin. The print gets a bought one instead."""
    if m.is_empty() or link.kind != "TURN" and link.style != "THREAD":
        return False
    if link.style == "THREAD":                                 # the rope: the thread takes its place
        most = 1.6
    a, b = box_of(m)
    o, d = np.asarray(link.origin, float), np.asarray(link.axis, float) / np.linalg.norm(link.axis)
    slim = 1.5
    if link.style in ("AUTO", "HINGE", "LOOSE") and link.lo is not None and link.hi is not None and abs(d[2]) < 0.7 \
            and link.hi - link.lo < math.radians(200):         # a big scale: a boom's pin is thicker (a slewing column is none)
        r = float(np.sort(b - a)[1]) / 2
        if r > most:
            most, slim = 10.0, 2.4
    mid = (a + b) / 2 - o
    if np.linalg.norm(mid - d * (mid @ d)) > most:
        return False
    V = as_mesh(m)[0] - o
    along = V @ d
    far = np.linalg.norm(V - along[:, None] * d, axis=1).max()
    if far > most:
        return False
    if link.style == "THREAD":
        return bool(np.ptp(along) >= 4.0 * far)
    return bool(np.ptp(along) >= slim * far and along.min() - far < 0 < along.max() + far)


def lies(q: pj.Link) -> bool:
    return abs(q.axis[2]) <= 0.8 * float(np.linalg.norm(q.axis))


def joints(links: list, solids: dict, sz: pj.Sizes, say, notes: list, stiff=None, skip=None, memo=None) -> tuple:
    """(what was made, body -> the body it is fused into, [(link, why, factor)] refused). ``solids`` is changed; ``skip``:
    joint -> the ways to fasten it that did not work with the finished pieces."""
    into = {b: b for b in solids}

    def top(b):
        while into[b] != b:
            b = into[b]
        return b
    for q in links:
        for b in (q.parent, q.child):
            if b not in into:
                into[b] = b
                solids[b] = _mf().Manifold()
    lo = min((box_of(m)[0][2] for m in solids.values() if not m.is_empty()), default=0.0)
    hi = max((box_of(m)[1][2] for m in solids.values() if not m.is_empty()), default=1.0)
    depth: dict = {}

    def deep(b, n=0):
        up = next((q for q in links if q.child == b), None)
        return 0 if up is None or n > 50 else 1 + deep(up.parent, n + 1)
    for q in links:
        depth[id(q)] = deep(q.child)
    done, refused = [], []
    for n, q in enumerate(sorted(links, key=lambda q: depth[id(q)])):
        say(n / max(1, len(links)), f"Making the joint {q.name}")
        a, b = top(q.parent), top(q.child)
        link = pj.Link(**{**q.__dict__, "parent": a, "child": b})
        P, C = solids[a], solids[b]
        why = None
        if stiff and stiff.get(q.name):
            why = pj.TooSmall(stiff[q.name])
        elif P.is_empty() or C.is_empty():
            why = pj.TooSmall("nothing is left of " + ("the part it sits on" if P.is_empty() else "what it moves"))
        elif link.kind == "TURN" and link.lo is not None and link.hi - link.lo < math.radians(0.5):
            why = pj.TooSmall("its two limits are the same, so it has no way to turn. Give it its range in Joints & Moving Parts")
        else:
            if link.style == "AUTO" and rocks(link, C, lo, hi - lo):
                link.style = "LOOSE"
                link.side = link.side or math.radians(3.0)
            box = _pass_box(link, C, 6.0 if link.style != "THREAD" else 1000.0)
            mine = {top(x) for x in _hangs_on(links, q.child)}
            others = [(x, solids[x], int(x in mine)) for x in solids if x not in (a, b) and not solids[x].is_empty()]
            others += [(d.link.name, h.solid, int((d.link.child if h.on else d.link.parent) in mine | {b}))
                       for d in done for h in d.hard]           # another joint's screw is in the way like any part
            full = link.style == "AUTO" and link.kind == "TURN" and link.lo is None and lies(link)
            try:
                try:
                    made, _p, c1 = pj.make(link, pj.cut_to(P, *box), C, sz, others, (skip or {}).get(q.name, ()), memo)
                    if full and (P - made.clear[a]).volume() < 0.9 * P.volume():
                        raise pj.TooSmall("a full turn would cut too much off the fixed part")
                except pj.TooSmall:
                    if not full or pj.is_wheel(link, C):
                        raise
                    link.lo, link.hi, link.style = -FREE, FREE, "HINGE"          # a boom: part of a turn, and said
                    made, _p, c1 = pj.make(link, pj.cut_to(P, *box), C, sz, others, (skip or {}).get(q.name, ()), memo)
                    made.part_turn = True
            except pj.TooSmall as e:
                why = e
                if sz.pin == "PLACE" and link.kind == "TURN":   # no room for the printed cones: a screw
                    try:
                        made, _p, c1 = pj.make(link, pj.cut_to(P, *box), C, dataclasses.replace(sz, pin="SCREW", tongue=2.0), others,
                                               (skip or {}).get(q.name, ()), memo)
                        why, made.note = None, "no room to print it in place: a screw instead"
                    except pj.TooSmall:
                        pass
            except Exception as e:                              # a shape nobody thought of: said, never a stop
                why = pj.TooSmall(f"it could not be worked out ({type(e).__name__})")
        if why is not None:
            refused.append((q, str(why), why.factor))
            if a != b:
                solids[a] = P + C
                solids[b] = _mf().Manifold()
                into[b] = a
            continue
        for d in done:                                          # what this joint clears is cleared from earlier ones too
            for side in (a, b):
                if side in d.add and side in made.clear and not made.clear[side].is_empty():
                    d.add[side] = d.add[side] - made.clear[side]
        solids[a], solids[b] = pj.finish(P, made, a), c1
        done.append(made)
    return done, {b: top(b) for b in into}, refused


def _hangs_on(links: list, body) -> set:
    out, todo = {body}, [body]
    while todo:
        b = todo.pop()
        for q in links:
            if q.parent == b and q.child not in out:
                out.add(q.child)
                todo.append(q.child)
    return out


def pose(M, link: pj.Link, v: float) -> np.ndarray:
    """What the joint's value does to a point of the moving side."""
    F = pj.frame(link.origin, link.axis)
    if link.kind == "SLIDE":
        S = np.eye(4)
        S[2, 3] = v
    else:
        c, s = math.cos(v), math.sin(v)
        S = np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])
    return M @ F @ S @ np.linalg.inv(F)


def places(made: list, values: dict) -> dict:
    """body -> 4 x 4 for joint values by name (bodies no joint moves stay)."""
    by_child = {m.link.child: m.link for m in made}

    def at(b, n=0):
        q = by_child.get(b)
        if q is None or n > 50:
            return np.eye(4)
        if hung[b]:                                             # on a thread: it goes along and hangs straight down
            A, o = at(q.parent, n + 1), np.asarray(q.origin, float)
            T = np.eye(4)
            T[:3, 3] = A[:3, :3] @ o + A[:3, 3] - o
            return T
        return pose(at(q.parent, n + 1), q, values.get(q.name, 0.0))
    hung = {m.link.child: m.style == "THREAD" for m in made}
    return {b: at(b) for b in set(by_child) | {m.link.parent for m in made}}


def under(made: list, body: int) -> set:
    out, todo = {body}, [body]
    while todo:
        b = todo.pop()
        for m in made:
            if m.link.parent == b and m.link.child not in out:
                out.add(m.link.child)
                todo.append(m.link.child)
    return out


def recheck(made: list, bodies: dict) -> list:
    """Every joint again, with the finished pieces: [(made, smallest distance, where)]."""
    out = []
    for m in made:
        q = m.link
        P, C = bodies.get(q.parent), bodies.get(q.child)
        if m.style == "THREAD" or P is None or C is None:
            out.append((m, None, None))
            continue
        back = np.linalg.inv(pj.frame(q.origin, q.axis))
        P = pj.cut_to(P, *_pass_box(q, C, 2.0))
        least, where = pj.check(q, m, pj.moved(P, back), pj.moved(C, back))
        m.least = least
        out.append((m, least, where))
    return out


def bumps(made: list, bodies: dict, most: float = 0.2) -> list:
    """Where the machine itself is in its own way: each joint through its range, against everything it does not sit on, and
    what it carries against what it sits on too, with the screws of the joints on it (task 1010).
    [(joint, 'at 40°')] – the CAD's own limits then reach too far for this pose of the others."""
    out = []
    light = {b: m.simplify(0.05) for b, m in bodies.items()}
    for m in made:
        q = m.link
        mine = under(made, q.child)
        rest = [b for b in bodies if b not in mine and b != q.parent]
        own = [(m2.link.child, m2.link.parent) for m2 in made if m2.style == "THREAD" and m2.link.child in mine]
        far = [(c, q.parent) for c in mine if c != q.child and (c, q.parent) not in own]
        screws = [(d.link.child if h.on else d.link.parent, h.solid) for d in made if d is not m for h in d.hard]
        screws = [(b, h) for b, h in screws if b in mine]
        if not (rest or own or far or screws):
            continue
        q_lo, q_hi = (-math.pi, math.pi) if q.lo is None or q.hi is None else (q.lo, q.hi)
        own0 = {c: (light[c] ^ light[r]).volume() for c, r in own if c in light and r in light}
        own += far
        steps = int(min(73, max(9, math.ceil((q_hi - q_lo) / math.radians(5)) + 1))) if q.kind == "TURN" else 9
        for v in np.linspace(q_lo, q_hi, steps):
            at = places(made, {q.name: float(v)})
            hit = 0.0
            for c in mine:
                if c not in light:
                    continue
                X = pj.moved(light[c], at.get(c, np.eye(4)))
                a, b = box_of(X)
                for r in rest:
                    c0, c1 = box_of(light[r])
                    if (a < c1).all() and (b > c0).all():
                        w = X ^ light[r]
                        if not w.is_empty() and most < w.volume() < 3.0:           # a little: on the real bodies
                            w = pj.moved(bodies[c], at.get(c, np.eye(4))) ^ bodies[r]
                        hit = max(hit, 0.0 if w.is_empty() else w.volume())
            for c, r in own:                                    # what hangs against what it hangs on
                if c in light and r in light:
                    X, Y = (pj.moved(light[x], at.get(x, np.eye(4))) for x in (c, r))
                    w = X ^ Y
                    hit = max(hit, 0.0 if w.is_empty() else w.volume() - own0.get(c, 0.0))
            for c, h in screws:                                 # a head that scratches is as bad as a wall
                X = pj.moved(h, at.get(c, np.eye(4)))
                a, b = box_of(X)
                for r in (*rest, q.parent):
                    if r in light and (a < box_of(light[r])[1]).all() and (b > box_of(light[r])[0]).all():
                        w = X ^ bodies[r]
                        hit = max(hit, 0.0 if w.is_empty() or w.volume() < 0.1 else most + w.volume())
            if hit > most:
                out.append((q.name, f"at {math.degrees(v):.0f}°" if q.kind == "TURN" else f"at {v:.0f} mm"))
                break
    return out


# ---- 5: does it stand ----------------------------------------------------------------------------------------------

def grams(m, st: dict) -> float:
    """About what a piece weighs as it is printed: solid walls (three lines), the rest filled ``infill`` %."""
    v = m.volume()
    rho = DENSITY[st["kind"]][0] / 1000.0
    if st["kind"] != "FILAMENT":
        return v * rho
    shell = min(v, m.surface_area() * 1.2)
    return (shell + (v - shell) * st["infill"] / 100.0) * rho


def stands(made: list, bodies: dict, st: dict) -> dict:
    """The worst place of the centre of weight over all poses against the outline of what stands on the ground."""
    mass, com, feet = {}, {}, []
    low = min(box_of(m)[0][2] for m in bodies.values())
    for b, m in bodies.items():
        V, T = as_mesh(m)
        P = V[T]
        w = np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2]))
        mass[b] = grams(m, st)
        com[b] = (P.sum(1) * w[:, None]).sum(0) / (4 * w.sum())
        if box_of(m)[0][2] < low + 0.6:
            feet.append(V[V[:, 2] < low + 0.6][:, :2])
    poly = pj.hull2(np.concatenate(feet))
    total = sum(mass.values())
    turn = [m for m in made if m.style not in ("LOOSE", "THREAD")]
    rng = np.random.default_rng(1)
    grid = []
    for m in turn:
        q = m.link
        lo, hi = (q.lo, q.hi) if q.lo is not None and q.hi is not None else (-math.pi, math.pi)
        n = 13 if hi - lo > math.radians(100) and q.kind == "TURN" else 3
        grid.append((q.name, np.unique(np.append(np.linspace(lo, hi, n), 0.0 if lo <= 0 <= hi else lo))))
    many = int(np.prod([len(g) for _n, g in grid])) if grid else 1
    if many <= 3000:
        import itertools
        poses = [dict(zip([n for n, _g in grid], c)) for c in itertools.product(*[g for _n, g in grid])]
    else:
        poses = [{n: float(rng.choice(g)) for n, g in grid} for _ in range(3000)]
    worst = (math.inf, None, None)
    for v in poses:
        at = places(made, v)
        c = sum(mass[b] * (at.get(b, np.eye(4)) @ np.append(com[b], 1.0))[:3] for b in bodies) / total
        d = pj.inside_by(poly, c[:2])
        if d < worst[0]:
            worst = (d, v, c)
    need = pj.weight_needed(poly, total, worst[2][:2])
    return {"room": worst[0], "pose": worst[1], "weight": need, "total": total, "low": low, "outline": poly,
            "mass": mass}


def below_ground(made: list, bodies: dict, low: float) -> dict:
    """For each joint that reaches under the tracks: how deep (mm) and where (x, y)."""
    out = {}
    for m in made:
        q = m.link
        if m.style in ("LOOSE", "THREAD") or q.lo is None or q.hi is None:
            continue
        lo, hi, deep = np.full(3, np.inf), np.full(3, -np.inf), 0.0
        mine = [b for b in under(made, q.child) if b in bodies]
        for v in np.linspace(q.lo, q.hi, 13):
            at = places(made, {q.name: float(v)})
            for b in mine:
                P = as_mesh(bodies[b])[0]
                A = at.get(b, np.eye(4))
                P = P @ A[:3, :3].T + A[:3, 3]
                if P[:, 2].min() < low - 0.3:
                    cut = as_mesh(pj.moved(bodies[b], A).trim_by_plane((0, 0, -1.0), -low))[0]
                    if len(cut):
                        lo, hi = np.minimum(lo, cut.min(0)), np.maximum(hi, cut.max(0))
                        deep = max(deep, low - float(cut[:, 2].min()))
        if deep > 0.3:
            out[q.name] = (lo, hi, deep)
    return out


# ---- all of it -----------------------------------------------------------------------------------------------------

def _fewer(m, tol: float):
    s = m.as_original().simplify(tol)                           # (without it the seams of earlier cuts are kept)
    s = m if s.is_empty() or abs(s.volume() - m.volume()) >= 0.01 * m.volume() else s
    cs = s.decompose()                                          # a hollow of nothing that is left of a seam is no body
    whole = [c for c in cs if c.volume() > 1e-3]
    return s if len(whole) == len(cs) or not whole else _mf().Manifold.compose(whole)


def _parted(m):
    """A body that touches itself along an edge reads as open once it is in a file: a groove of 0.06 mm along that edge; does
    that not end it (a slit of nanometres inside), a bead, and last a thin layer over all of them."""
    for how, half in (("cut", 0.03), ("add", 0.03), ("layer", 0.01)):
        c = np.array([[x, y, z] for x in (-half, half) for y in (-half, half) for z in (-half, half)])
        q = m
        for _n in range(4):
            e = files.bad_edges(*as_mesh(q))[:200]
            if not len(e):
                break
            b = union([_mf().Manifold.hull_points((x[:, None] + c[None]).reshape(-1, 3)) for x in
                       (e if how != "layer" else [e.reshape(-1, 3)])])
            if how == "layer":                                  # only where the body is on both its sides: no skin over a hole
                d = np.zeros(3)
                d[int(np.argmin(np.subtract(*box_of(b)[::-1])))] = 0.05
                b = b ^ m.translate(tuple(d)) ^ m.translate(tuple(-d))
            q = _fewer(q - b if how == "cut" else q + b, 0.004)
            if abs(q.volume() - m.volume()) > 0.01 * m.volume():
                break
            if files.writes(*as_mesh(q)):
                return q
    return m


def _loops(parts: list, links: list) -> dict:
    """joint -> the made loop that runs over wheels on both its sides: a printed loop is one stiff piece, so that joint
    cannot move (task 1010). A loop whose wheels all sit on one moving part goes with that part."""
    up = {q.child: q for q in links}

    def chain(b):
        out = []
        while b in up and len(out) < 60:
            out.append(up[b])
            b = up[b].parent
        return out
    out: dict = {}
    for p in parts:
        on = sorted({int(b) for b in p.get("loop") or ()})
        name = p.get("loop_name") or p["name"]
        if len(on) == 1:
            p["body"] = on[0]
        elif on:
            ways = [chain(b) for b in on]
            shared = set.intersection(*({q.name for q in w} for w in ways))
            for w in ways:
                for q in w:
                    if q.name not in shared:
                        out.setdefault(q.name, name)
            common = next((q.child for q in ways[0] if q.name in shared), None)
            p["body"] = common if common is not None else ways[0][-1].parent if ways[0] else on[0]
    return out


def loop_costs(parts: list, rows: list) -> dict:
    """{joint: loop} for the window, before anything is made: what ``work`` does with the same parts and joints."""
    return _loops([dict(p) for p in parts if p.get("loop")], [link_of(j, 1.0) for j in rows])


def trial_words(res: dict) -> dict:
    """What a trial (``work(..., trial=True)``) says to the window: which joints move, which stay stiff and what helps."""
    stiff = {q.name for q, _w, _f in res["refused"]}
    text: dict = {}
    for kind, name, t in res["notes"]:
        if kind == "joint" and name in stiff:
            text.setdefault(name, t)
    return {"joints": [{k: j[k] for k in ("name", "style", "least", "warn")} for j in res["joints"]],
            "thick": [t for kind, _n, t in res["notes"] if kind == "thick"],
            "pins": [t for kind, _n, t in res["notes"] if kind == "pin"],
            "stiff": [[n, text.get(n, f"{n}: printed stiff")] for n in sorted(stiff)],
            "look": [t for kind, _n, t in res["notes"] if kind in ("deep", "bump")], "seconds": round(res["seconds"], 1)}


def _joint_pieces(pieces: list, m, body: int) -> list:
    """The pieces of a body its side of the joint is made of."""
    add = m.add.get(body)
    here = [p for p in pieces if p.body == body]
    if add is None or not here:
        return here
    got = [(p, _shared(p.solid, add)) for p in here]
    most = max(v for _p, v in got)
    return [p for p, v in got if v > max(0.05 * most, 0.01)]


GAP_WORDS = "is too small to put it together by hand"
ROOM = pf.LOSS - 0.005             # mm: so much stays free on the way in, or it does not go in with a printer 0.15 mm off


def put_together(m, pieces: list, whole: dict) -> tuple:
    """(does it go together, what must be done before the other pieces are glued on). The whole sides first; then only the
    pieces that carry the joint."""
    q = m.link
    if m.place or not m.ways:
        return True, ""
    back = np.linalg.inv(pj.frame(q.origin, q.axis))
    P, C = (pj.moved(whole[b], back) for b in (q.parent, q.child))
    m.way = pj.goes_in(q, m, P, C)
    if m.way[0] >= ROOM:
        return True, ""
    few = [_joint_pieces(pieces, m, b) for b in (q.parent, q.child)]
    p1, c1 = (pj.moved(union([p.solid for p in ps]), back) for ps in few)
    names = [", ".join(p.name for p in ps) for ps in few]
    for a, b, first in ((P, c1, (1,)), (p1, C, (0,)), (p1, c1, (0, 1))):
        if all(len(few[i]) == sum(1 for p in pieces if p.body == (q.parent, q.child)[i]) for i in first):
            continue                                            # nothing else is glued to them: the same as before
        way = pj.goes_in(q, m, a, b)
        if way[0] >= ROOM and _follow(m, pieces, [few[i] for i in first], back):
            m.way = way
            return True, "put it together first, with only " + " and ".join(names[i] for i in first) + \
                ", then glue the other pieces on"
    return False, ""


def _follow(m, pieces: list, first: list, back) -> bool:
    """Can the pieces that are glued on afterwards still get to their places?"""
    q = m.link
    held = {id(p) for ps in first for p in ps}
    bodies = {ps[0].body for ps in first if ps}
    all_ = [(p, pj.moved(p.solid, back)) for p in pieces if p.body in (q.parent, q.child)]
    todo = [e for e in all_ if e[0].body in bodies and id(e[0]) not in held]
    here = [e for e in all_ if e not in todo]
    ways = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    start = m.ways[0][1]
    pose = lambda p, s: s if p.body == q.parent else s.translate((0.0, 0.0, start)) if q.kind == "SLIDE" else pj.turned(s, start)
    for _n in range(len(todo)):                                 # one that comes off frees the way for the next
        for e in todo:
            rest = union([pose(*x) for x in here + todo if x is not e])
            own = [tuple(back[:3, :3] @ np.asarray(w, float)) for w in (e[0].way,) if len(w)]
            if any(pf.pull(pose(*e), rest, d) > 0 for d in own + ways):
                break
        else:
            return False
        todo = [x for x in todo if x is not e]
        if not todo:
            break
    return True


def fastened(m, whole: dict, made: list) -> str:
    """'' or what is in the way of a joint's screw, nut or screwdriver, with every finished part there."""
    if not m.hard:
        return ""
    q = m.link
    back_ = np.linalg.inv(pj.frame(q.origin, q.axis))
    mine = under(made, q.child)
    far = pj.FAR if q.kind == "SLIDE" else 12.0
    sides: dict = {0: [], 1: []}
    for b, s in whole.items():
        s = pj.cut_to(pj.moved(s, back_), (-far, -far, -pj.FAR), (far, far, pj.FAR))
        if not s.is_empty():
            sides[int(b in mine)].append((b, s))
    for d in made:
        if d is not m:
            for h in d.hard:
                sides[int((d.link.child if h.on else d.link.parent) in mine)].append((d.link.name, pj.moved(h.solid, back_)))
    poses, back = pj.seen(q, q.side if m.style == "LOOSE" else 0.0, m.neck)
    hard = [pf.Hard(h.what, pj.moved(h.solid, back_), None if h.way is None else pj.moved(h.way, back_), h.on) for h in m.hard]
    said, m.first = pf.trouble(hard, sides, poses, back, {q.parent, q.child})
    if not said and q.kind == "TURN":
        said = pf.loose_head(hard, sides)
    m.no = [m.option]
    if said:                                                    # what the other parts shut for the other ways too: in one go
        rest = {k: [(n, s) for n, s in v if n not in (q.parent, q.child)] for k, v in sides.items()}
        m.no += [o.name for o in m.options if o.name != m.option
                 and pf.trouble(o.hard, rest, poses, back, {q.parent, q.child})[0]]
    return said


SPEND = 45.0                       # s: how long scales are tried for the joints that stay stiff


def tried_scales(job: dict, meshes: list, refused: list, st: dict, spent: float, say) -> dict:
    """joint -> the scale at which it really moves (the whole way tried as for the real one), or None: tried, stays stiff.
    ``refused`` = [(joint, factor)]. Only the parts of the bodies these joints sit on are made, a few scales, for a while."""
    names = {q.name for q, _f in refused}
    js = [{k: v for k, v in j.items() if k not in ("stiff", "skip", "part_turn")} for j in job["joints"] if j["name"] in names]
    on = {j["parent"] for j in js} | {j["child"] for j in js}
    parts = [p for p in job["parts"] if int(p.get("body", 0)) in on or set(p.get("loop") or ()) & on]
    if not parts:
        return {}
    out: dict = {}
    alone: set = set()                                          # no time to try it with all the others
    r = max(st["ratio"] / f if f > 1.0 else st["ratio"] * 0.9 for _q, f in refused)
    t0, last = time.perf_counter(), None
    for n in range(4):
        scale = round_scale(min(r, 0.97 * st["ratio"]))
        if scale == last or scale < st["ratio"] / 4:
            break
        last = scale
        t1 = time.perf_counter()
        say(n / 4, f"Trying 1 : {scale} for {', '.join(sorted(names - set(out)))}")
        got = [j for j in js if j["name"] not in out]
        try:
            res = work({**job, "parts": parts, "joints": got, "settings": {**job["settings"], "ratio": float(scale)}}, meshes,
                       None, trial=True, scales=False)
            ok = {m.link.name for m in res["made"]}
            if ok and len(js) < len(job["joints"]):             # with every other joint of the machine there too
                if time.perf_counter() - t0 + 1.5 * spent > SPEND:
                    alone |= ok
                else:
                    all_ = [next((x for x in js if x["name"] == j["name"]), j) for j in job["joints"]]
                    res = work({**job, "joints": all_, "settings": {**job["settings"], "ratio": float(scale)}}, meshes,
                               None, trial=True, scales=False)
                    ok &= {m.link.name for m in res["made"]}
            out.update({n: scale for n in ok})
        except (ValueError, MemoryError):
            pass
        took = time.perf_counter() - t1
        if len(out) == len(names) or time.perf_counter() - t0 + 2 * took > SPEND:
            break
        r = scale * 0.8
    return {**{n: None for n in names}, **out, "": last, "alone": alone}


def work(job: dict, meshes: list, say=None, trial: bool = False, scales: bool = True, kept=None) -> dict:
    """The job's pieces, joints, notes and numbers (nothing is written yet). ``trial``: only as far as the joints are
    known – the window asks this before Make, with the same functions, so both say the same. ``scales``: for a joint that
    stays stiff, try the scales at which it may move; ``kept``: the closed parts of the round before this one."""
    say = say or (lambda share, text="": None)
    t0 = time.perf_counter()
    times: dict = {}

    def lap(name):
        times[name] = round(time.perf_counter() - t0 - sum(times.values()), 2)

    def part_of(a, b):
        return lambda share, text="": say(a + (b - a) * share, text)
    st = settings(job["settings"])
    k = 1000.0 / st["ratio"]
    notes: list = []
    say(0.01, "Looking at the parts")
    parts = [{**p, **{n: files.clean(p[n]) for n in ("name", "group", "assembly") if p.get(n)}} for p in job["parts"]]
    parts = level(parts)
    boxes = [np.ptp(np.asarray(V, float), axis=0) if len(V) else np.zeros(3) for V, _t in meshes]
    looped = _loops(parts, [link_of(j, k) for j in job.get("joints", [])])
    keep, _ = wanted(parts, boxes, k, st, notes)
    if st["inside"]:
        say(0.015, "Looking for parts nobody sees")
        gone = unseen(parts, meshes, job.get("joints", []))
        for name in dict.fromkeys(parts[i]["name"] for i in keep if i in gone):
            n = sum(1 for i in keep if i in gone and parts[i]["name"] == name)
            notes.append(("left", name, (f"{n} × " if n > 1 else "") + f"{name}: hidden inside, nobody sees it"))
        keep = [i for i in keep if i not in gone]
    for name, why in job.get("left", []):
        notes.append(("left", name, f"{name}: {why}"))
    fine = 0.025 * min(2.4, max(1.0, len(keep) / 500))           # many parts: 0.06 mm at most, under a printer's layer
    rules = Rules(wall=st["wall"], hole=st["hole"], detail=min(1.0, st["small"]), smooth=fine)
    shapes = kept or Shapes(meshes, k, rules)
    items, changes, lost = [], {}, {}
    for n, i in enumerate(keep):
        p = parts[i]
        if n % 10 == 0:
            say(0.02 + 0.28 * n / max(1, len(keep)), f"Making closed bodies: {n} of {len(keep)} parts")
        m, sh = shapes.get(p["mesh"], p["at"])
        name = p["name"]
        if m.is_empty():
            lost.setdefault(name, [0, sh.lost or "nothing is left of it"])[0] += 1
            continue
        colour = tuple(p.get("colour") or (0.7, 0.7, 0.7))
        items.append(pp.Item(name, m, files.hex_colour(files.screen(colour)), p.get("assembly") or "Model", colour,
                             int(p.get("body", 0)), p.get("group") or ""))
        changes[id(items[-1])] = sh
    if not items:
        raise ValueError("nothing is left to print at this scale: choose a bigger model")
    lap("bodies")

    links = through_empty([link_of(j, k) for j in job.get("joints", [])], {it.body for it in items})
    pins: list = []
    for q in links:
        got = [it for it in items if it.body in (q.parent, q.child) and is_pin(it.solid, q)]
        if got and len(got) < len(items):
            for it in got:
                pins.append((it, q.name))
            items = [it for it in items if not any(it is x for x in got)]
    bodies: dict = {}
    for it in items:
        bodies.setdefault(it.body, []).append(it.solid)
    solids = {b: union(ms) for b, ms in bodies.items()}
    sz = pj.Sizes(gap=st["gap"], pin=st["pin"], eye=1.4 if st["kind"] == "FILAMENT" else 1.2,
                  tongue=2.0 if st["pin"] != "PLACE" else 2.4, cheek=max(1.6, 2 * st["wall"]))
    stiff = {j["name"]: j["stiff"] for j in job.get("joints", []) if j.get("stiff")}
    stiff.update({n: f"{loop} runs over wheels on both its sides and is printed as one stiff piece. Leave the loop out and "
                     "buy one that fits, or leave this joint out" for n, loop in looped.items()})
    made, into, refused = joints(links, solids, sz, part_of(0.30, 0.55), notes, stiff,
                                 {j["name"]: j["skip"] for j in job.get("joints", []) if j.get("skip")}, shapes.joints)
    fixed = {q.name for q, _w, _f in refused}
    partly = {m.link.name for m in made if m.part_turn}
    for j in job.get("joints", []):
        if j["name"] not in fixed and j.get("lo") is None and j.get("hi") is None and (j["name"] in partly or link_of(j, k).lo is not None):
            notes.append(("joint", j["name"], f"{j['name']}: has no limits in the app – made for "
                          + ("45° each way" if j["kind"] == "TURN" else "20 mm of travel")
                          + ". Tick Limits on the joint for its own range"))
        elif j["name"] not in fixed and (j.get("lo") is None) != (j.get("hi") is None) and j.get("style") != "THREAD":
            q = link_of(j, k)
            a, b, unit = (math.degrees(q.lo), math.degrees(q.hi), "°") if q.kind == "TURN" else (q.lo, q.hi, " mm on the print")
            notes.append(("joint", j["name"], f"{j['name']}: has only a {'lower' if j.get('hi') is None else 'upper'} limit in the "
                          f"app – made for {a:.0f} to {b:.0f}{unit}. Tick both limits on the joint for its own range"))
    items += [it for it, of in pins if of in fixed]              # a joint that stays stiff keeps the machine's own pin
    # Only parts still being printed have a wall or a hole to change. Copies with
    # the same name can be on different joints, including one that stayed stiff.
    thin, sheets, holes, turned = {}, {}, {}, {}
    for it in items:
        name, sh = it.name, changes[id(it)]
        if sh.thin:
            t = thin.setdefault(name, [0, sh.thin])
            t[0], t[1] = t[0] + 1, min(t[1], sh.thin)
        for d, v in ((sheets, sh.sheets), (holes, sh.holes), (turned, sh.turned + sh.closed)):
            if v:
                d[name] = d.get(name, 0) + v
    for name, (n, t) in sorted(thin.items(), key=lambda e: e[1][1]):
        notes.append(("thick", name, f"{name}: {f'{t:.2f}' if t >= 0.01 else 'under 0.01'} mm on the print at its thinnest, "
                                     f"made {st['wall']:g} mm"))
    for name, n in sheets.items():
        notes.append(("sheet", name, f"{name}: a surface without thickness, made {st['wall']:g} mm thick"))
    for name, (n, why) in lost.items():
        notes.append(("lost", name, f"{n} × {name}: {why}, left out"))
    for name, n in holes.items():
        notes.append(("hole", name, f"{name}: {n} hole{'s' if n > 1 else ''} under {st['hole']:g} mm closed"))
    for name, n in turned.items():
        notes.append(("mend", name, f"{name}: open or inside-out faces mended"))
    of_pin: dict = {}
    for it, of in pins:
        if of not in fixed:
            of_pin.setdefault(it.name, []).append(of)
    for name, of in of_pin.items():
        notes.append(("pin", name, f"{name}: on the axis of {', '.join(dict.fromkeys(of))} – a bought pin or a thread takes its place"))
    for it in items:
        it.body = into.get(it.body, it.body)
    lap("joints")

    extras = []
    for m in made:
        for b in (m.link.parent, m.link.child):
            extras.append(pp.Extra(b, m.link.name, m.clear.get(b), m.add.get(b), m.holes.get(b), m.lie))
    bed = pp.Bed(tuple(st["space"]), tuple(tuple(q) for q in st["keep_off"]), min(st["room"], min(st["space"][:2]) / 8),
                 st["room"])
    room = pp.room(bed)
    reach = max(0.15, 0.25 * st["wall"])
    how = pp.ONE if st["how"] == pp.SPACE else st["how"]
    moving = {m.link.child: m.link.name for m in made}
    for it in items:                                            # "Slew - Belts", "CRAWLER", "Boom"
        on = moving.get(it.body, "")
        if st["how"] == pp.GROUP:
            what = re.sub(r"\s*#[0-9A-Fa-f]{6}$", "", it.label)
            what = it.name if what in ("", "Colour") else what   # the sorting's own name for "no kind found"
            it.label = f"{on} - {what}" if on else what
        elif st["how"] == pp.ASSEMBLY:
            it.label = re.sub(r"(?i)[ ._-]asm$", "", it.assembly) or it.assembly
        else:
            it.label = on or st["name"]
    pieces, dowels, notes = pp.build(items, extras, how, room, st["fit"], reach, part_of(0.55, 0.85), notes, st["wall"])
    lap("pieces")

    say(0.86, "Moving every joint through its whole range")
    whole: dict = {}
    for p in pieces:
        whole.setdefault(p.body, []).append(p.solid)
    whole = {b: union(ms) for b, ms in whole.items()}
    table, tight, skips, stuck, empty = [], [], {}, [], []
    for m, least, where in recheck(made, whole):
        q = m.link
        row = {"name": q.name, "style": m.style, "least": least, "eye": m.eye, "was": m.was, "how": m.how,
               "bought": m.bought, "lo": q.lo, "hi": q.hi, "kind": q.kind, "stops": m.stops, "note": m.note,
               "option": m.option, "hold": list(m.hold), "warn": m.warn, "way": m.way[0]}
        if m.place and st["gap"] < 0.3 and not row["warn"]:
            row["warn"] = "faces that lie above each other print together at this gap: choose at least 0.3 mm"
        _amber(row)
        table.append(row)
        if least is not None and least < 0.35 * st["gap"]:
            tight.append(q.name)
            continue
        if least is not None and least > 0.59 and st["gap"] < 0.55:             # nothing near it any more: that is no joint
            empty.append(q.name)
            continue
        if q.kind == "TURN" and m.style in ("HINGE", "LOOSE", "TURNTABLE") and m.stops and q.lo is not None:
            _no_stop(row, m, whole)
        said = fastened(m, whole, made)
        if said:                                                # another way to fasten it, with everything there now
            skips.setdefault(q.name, []).extend(m.no)
            continue
        if m.first:
            on = sorted({d.link.name for d in made for b in m.first if b in (d.link.child, d.link.name) and d is not m})
            row["how"] = m.how = f"put its screw in before {' and '.join(on) or 'the others'} {'are' if len(on) > 1 else 'is'} put " \
                f"together. {m.how[:1].upper()}{m.how[1:]}"
        good, first = put_together(m, pieces, whole)
        row["way"] = m.way[0]
        if not good:
            stuck.append(q.name)
        elif first:
            row["how"] = m.how = f"{first}. {m.how[:1].upper()}{m.how[1:]}"
    if tight or skips or stuck or empty:                                  # two joints in one place, say: made again with that known
        js = [{**j, "stiff": j.get("stiff") or ("the finished pieces would touch on the way" if j["name"] in tight else
                                                "what holds it was cut away where two pieces are fitted into one another"
                                                if j["name"] in empty else
                                                f"a gap of {st['gap']:g} mm {GAP_WORDS}: choose 0.2 mm or more"
                                                if j["name"] in stuck and st["gap"] <= ROOM else
                                                "its two sides cannot be put together: there is no straight way in"
                                                if j["name"] in stuck else ""),
               "skip": list(j.get("skip") or ()) + skips.get(j["name"], [])} for j in job["joints"]]
        return work({**job, "joints": js}, meshes, say, trial, scales, shapes)
    _refused_words(job, meshes, refused, looped, st, notes, scales, time.perf_counter() - t0, part_of(0.86, 0.88))
    for name, where in bumps(made, whole):
        notes.append(("bump", name, f"{name}: runs against another part of the machine {where} (the others as shown now)"))
    stand = stands(made, whole, st) if whole else None
    deep = below_ground(made, whole, stand["low"]) if stand else {}
    for name, text in _hanging_words(made, deep, whole, stand):
        notes.append(("deep", name, text))
    lap("check")
    if trial:
        return {"settings": st, "made": made, "joints": table, "notes": list(dict.fromkeys(notes)), "refused": refused,
                "times": times, "bodies": whole, "seconds": time.perf_counter() - t0}

    pieces = _in_place(made, pieces)
    base = _plate(job, st, whole, stand, deep, made, notes)
    say(0.90, "Laying the pieces on the printer")
    more = []
    for name, m in base:
        p = pp.Piece(name, m, -1, colour=(0.35, 0.37, 0.38))
        x, d = pp.cut_to_space(p, room, st["fit"], notes)
        if len(x) > 1:
            for i, q in enumerate(x, 1):
                q.name = f"{name} {i}"
        more += x
        dowels += d
    pegs: dict = {}
    for d, length in dowels:
        pegs[(d, round(length, 1))] = pegs.get((d, round(length, 1)), 0) + 1
    from .print_joints import disc
    for (d, length), n in sorted(pegs.items()):
        if d == 1.75:
            continue
        for i in range(n):
            more.append(pp.Piece(f"Dowel {d:g} x {length:g}" + (f" no. {i + 1}" if n > 1 else ""),
                                 disc(d / 2, 0, length, 32), -2, colour=(0.8, 0.8, 0.8)))
    pieces = pp.clean(pieces + more)
    for p in pieces:
        if p.loose and p.goal is not None and not p.parts:
            notes.append(("loose", p.name, f"{p.name}: a bit of it came off when room was made for something else – glue it back"))
    pp.own_names(pieces)
    pp.number(pieces)
    for p in pieces:
        p.solid = _fewer(p.solid, 0.004)
    beds, names = _on_beds(pieces, bed, st, made)
    for p in pieces:                                            # until no two corners are one in the file's 32 bits
        for tol in (0.006, 0.01, 0.02, 0.03, 0.045):
            if files.sound(*as_mesh(pj.moved(p.solid, p.turn))):
                break
            p.solid = _fewer(p.solid, tol)
        m = pj.moved(p.solid, p.turn)
        if not files.writes(*as_mesh(m)):
            p.solid = pj.moved(_parted(m), np.linalg.inv(p.turn))
    lap("laying")
    bought: dict = {}
    for m in made:
        for what, n in m.bought:
            bought[what] = bought.get(what, 0) + n
    for (d, length), n in pegs.items():
        if d == 1.75:
            what = f"1.75 mm filament, {length:.0f} mm long (dowel)"
            bought[what] = bought.get(what, 0) + n
    _stand_words(stand, deep, st, notes, bool(base), made)
    notes = list(dict.fromkeys(notes))
    return {"settings": st, "pieces": pieces, "made": made, "joints": table, "notes": notes, "bought": bought,
            "beds": beds, "bed_names": names, "stand": stand, "deep": deep, "times": times, "bodies": whole, "refused": refused,
            "parts": len(parts), "printed": len(items), "seconds": time.perf_counter() - t0,
            "project": str(job.get("project") or "")}


def tone_of(colour, swap=()) -> str:
    """Which of two colours a piece gets: by how bright it is on the screen; ``swap`` = the colours the user sent to the other."""
    c = files.screen(colour)
    light = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] >= 0.5
    return "light" if light != (files.hex_colour(c) in swap) else "dark"


def _on_beds(pieces: list, bed, st: dict, made: list) -> tuple:
    """(how many beds, their names). With two colours at a time each colour has beds of its own, and the small pieces that
    carry a joint – arms, eyes – are printed solid on beds of their own; a bed's name says how it is printed."""
    pp_names = []
    if not st["two"]:
        n = pp.pack(pieces, bed)
        pp_names = [""] * n
    else:
        by: dict = {}
        tones: dict = {}
        for p in pieces:
            p.tone = tone_of(p.colour, st["swap"])
            p.full = bool(p.lies) and p.solid.volume() < 6000.0 or bool(p.sides)
            by.setdefault((p.tone != "light", p.full), []).append(p)
            t = tones.setdefault(p.tone, {})
            t[p.colour] = t.get(p.colour, 0.0) + p.solid.volume()
        n = 0
        for (dark, full), ps in sorted(by.items()):
            k = pp.pack(ps, bed)
            for p in ps:
                p.plate += n
                p.colour = max(tones[p.tone].items(), key=lambda e: e[1])[0]
            n += k
            pp_names += [f"{'dark' if dark else 'light'}, " + ("solid" if full else f"{st['infill']:g} percent filling")] * k
    for p in pieces:
        m = pj.moved(p.solid, p.turn)
        wide = max(pp.ceilings(m), key=lambda e: e[1], default=None)
        if wide and wide[1] >= 12.0:
            p.notes.append(f"a flat underside about {wide[1]:.0f} mm across, {wide[0]:.0f} mm above the bed: support it, or let "
                           "it bridge the short way")
        for q in made:
            for b in (q.link.parent, q.link.child):
                if q.style == "THREAD" or p.body != b or q.add.get(b) is None:
                    continue
                lo, hi = box_of(q.add[b])
                near = pj.cut_to(p.solid, lo - 0.3, hi + 0.3)
                if near.is_empty() or _shared(near, q.add[b]) < 0.3 * q.add[b].volume():
                    continue
                if any(z > 0.5 for z, _w in _roofs(pj.moved(near, p.turn))):
                    p.notes.append(f"a slot of {q.link.name} may get supports inside: take them out from its open side and try the "
                                   "pin before you put it together")
                    break
    return n, pp_names


def _roofs(m) -> list:
    """[(height, mm²)] of the undersides of a bit of a piece."""
    V, T = as_mesh(m)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) / 2
    low = V[:, 2].min()
    z = V[T][:, :, 2].mean(1)
    f = (n[:, 2] < -0.9 * np.linalg.norm(n, axis=1)) & (z > low + 0.3) & (z < V[:, 2].max() - 0.8)
    return [(float((z[f] * -n[f, 2]).sum() / -n[f, 2].sum() - low), float(-n[f, 2].sum()))] if -n[f, 2].sum() > 4.0 else []


def _in_place(made: list, pieces: list) -> list:
    """Printed in place: the two pieces that carry the joint are **one print** from here on – one piece on the bed, in the
    check and on the sheet, though its two sides never touch (task 1010)."""
    for m in made:
        if not m.place:
            continue
        got = []
        for b in (m.link.parent, m.link.child):
            add = m.add.get(b)
            here = [(p, s) for p in pieces for n, s in (p.sides or [(p.body, p.solid)]) if n == b]
            got.append(max(here, key=lambda e: _shared(e[1], add))[0] if here and add is not None else None)
        a, b = got
        if a is None or b is None or a is b:
            continue
        a.sides = (a.sides or [(a.body, a.solid)]) + (b.sides or [(b.body, b.solid)])
        a.solid = _mf().Manifold.compose([s for _n, s in a.sides])
        a.parts += b.parts
        a.lies += b.lies
        a.notes += b.notes
        a.name = f"{a.name} + {b.name}"
        a.also += ([(b.goal, "the side that moves")] if b.goal is not None else []) + b.also
        a.notes.append("two sides that turn in each other, printed together: no glue in the gap between them")
        b.became = [a]
        pieces = [p for p in pieces if p is not b]
    return pieces


def _refused_words(job, meshes, refused, looped, st, notes, scales: bool, spent: float, say) -> None:
    """Every joint that stays stiff: why, at which scale it was seen to move, what to buy instead."""
    ask = [(q, f) for q, why, f in refused if q.name not in looped and q.style != "THREAD" and GAP_WORDS not in why]
    at = tried_scales(job, meshes, ask, st, spent, say) if scales and ask else {}
    for q, why, _f in refused:
        text = f"{q.name}: fixed in the pose shown – {why}"
        if q.name not in looped:
            if at.get(q.name):
                text += f". At 1 : {at[q.name]} it moves (tried{' on its own' if q.name in at.get('alone', ()) else ''})"
            elif q.name in at and at.get(""):
                text += f". Tried up to 1 : {at['']}: it stays fixed there too"
            style = q.style if q.style in pj.BUY else "SLIDE" if q.kind == "SLIDE" else "AXLE" if q.lo is None else \
                "TURNTABLE" if abs(q.axis[2]) > 0.9 else "HINGE"
            text += f". Or {pj.BUY[style]}"
        notes.append(("joint", q.name, text))


def _hanging_words(made: list, deep: dict, whole: dict, stand) -> list:
    """[(joint, words)]: from where on something that hangs on a thread lies on the table."""
    out = []
    hung = [m for m in made if m.style == "THREAD" and m.link.child in whole]
    for m in made:
        q = m.link
        if m.style in ("LOOSE", "THREAD") or q.lo is None or q.hi is None or stand is None:
            continue
        for h in hung:
            if h.link.child not in under(made, q.child):
                continue
            z0 = box_of(whole[h.link.child])[0][2]
            fine = np.linspace(q.lo, q.hi, max(3, int(math.degrees(q.hi - q.lo) * 2) + 1 if q.kind == "TURN" else 41))
            low = np.array([z0 + places(made, {q.name: float(v)})[h.link.child][2, 3] for v in fine])
            down = low < stand["low"] - 0.05
            if not down.any() or down.all():
                continue
            zero = int(np.argmin(np.abs(fine)))
            hits = np.flatnonzero(down)
            v = fine[hits[np.argmin(np.abs(hits - zero))]]
            where = f"{math.degrees(v):.0f}°" if q.kind == "TURN" else f"{v:.0f} mm"
            out.append((q.name, f"{q.name}: from {where} on, what hangs on {h.link.name} lies on the table, at the end "
                                f"{stand['low'] - low.min():.0f} mm of thread too long. Raise the joint below it first, or stop there"))
    return out


def _shared(m, add) -> float:
    v = m ^ add
    return 0.0 if v.is_empty() else v.volume()


def _plate(job, st, whole, stand, deep, made, notes) -> list:
    if not st["base"] or stand is None:
        return []
    from . import print_plate
    low = stand["low"]
    lo = np.min([box_of(m)[0] for m in whole.values()], 0)
    hi = np.max([box_of(m)[1] for m in whole.values()], 0)
    # the plate carries what stands on the ground, not a boom far out
    poly = stand["outline"]
    lo[:2], hi[:2] = poly.min(0), poly.max(0)
    lanes, trench = [], None
    if st["ground"]:
        sets = [m for m in made if m.style == "LOOSE"]
        if sets:
            side = max((np.asarray(m.link.origin, float) @ np.abs(np.asarray(m.link.axis, float)) for m in sets))
            for n, m in enumerate(sorted(sets, key=lambda m: m.link.origin[0])):
                q = m.link
                ax = np.abs(np.asarray(q.axis, float))
                if np.asarray(q.origin, float) @ ax < side - 5.0:
                    continue
                a, b = box_of(whole[q.child])
                d = np.array([ax[1], ax[0]])
                half = float((b - a)[:2] @ d) / 2 + 2.0
                wide = float((b - a)[:2] @ d[::-1]) / 2 + 2.0
                tilt = 0.6 * min(abs(q.lo or 0.0), abs(q.hi or 0.0), math.radians(12))
                lanes.append((((a + b) / 2)[:2], half, wide, d, tilt * (1 if n % 2 else -1)))
        if deep:
            name, (a, b, down) = max(deep.items(), key=lambda e: e[1][2])
            trench = (a - 1.5, b + 1.5, min(down + 0.8, st["trench"]))
            if down + 0.8 > st["trench"]:
                notes.append(("deep", name, f"{name}: reaches {down:.0f} mm under the tracks, the trench is {st['trench']:g} mm "
                                            "deep: it stops on the bottom"))
    texts = [(np.asarray(v, float), np.asarray(t, int)) for v, t in job.get("texts", [])]
    logo = np.asarray(job["logo"], bool) if job.get("logo") is not None else None
    got = print_plate.base_plate(lo[:2], hi[:2], {"letters": st["letters"], "letter": 7.0}, texts, logo, st["wall"], lanes,
                                 trench, notes)
    return [(n, m.translate((0, 0, low))) for n, m in got]


def _stand_words(stand, deep, st, notes, plate: bool, made=()) -> None:
    if stand is None:
        return
    slides = {m.link.name for m in made if m.link.kind == "SLIDE"}
    where = ", ".join(f"{n} {v:.0f} mm" if n in slides else f"{n} {math.degrees(v):.0f}°"
                      for n, v in (stand["pose"] or {}).items() if abs(v) > 0.01)[:140]
    if stand["weight"] > 0:
        w = max(5.0, math.ceil(stand["weight"] / 5) * 5)
        notes.append(("stand", "Standing", f"It would tip over{' with ' + where if where else ''}. Glue about {w:.0f} g (steel balls, nuts, "
                                           "fishing lead) low in the middle of the machine, or fill the lowest pieces "
                                           "100 %"))
    else:
        notes.append(("stand", "Standing", f"It stands by itself in every pose: {max(0.0, stand['room']):.0f} mm to spare in the worst one"
                      + (f" ({where})" if where else "")))
    if deep and not (plate and st["ground"]):
        name, (_a, _b, down) = max(deep.items(), key=lambda e: e[1][2])
        notes.append(("deep", name, f"{name}: goes {down:.0f} mm under the tracks – put the model at the edge of a table or "
                                    "tick Ground with a trench"))


# ---- 6: the files --------------------------------------------------------------------------------------------------

def write(res: dict, folder: str, say=None) -> dict:
    """The files of ``work``'s result in ``folder``, in place of the set that is there – once the new one is whole
    (``print_set``); stopped before that, the old one is untouched. Returns the list for the app, ``folder`` = where it is."""
    mine = [res["project"]] if res.get("project") else []
    new = print_set.fresh(folder, mine)
    try:
        got = write_set(res, new, say)
        to, words = print_set.put(new, folder, mine, sound=not got["wrong"])
    except BaseException:
        print_set.drop(new)
        raise
    return {**got, "folder": to, "where": words}


def _back_3mf(full: str, path: str, got: list, space) -> list:
    """What is wrong with a written 3MF file, read back: [(piece, "3MF", words)]."""
    back = files.read_3mf(full)
    out = [(path, "3MF", "pieces are missing")] if len(back) != len(got) else []
    for (nm, V, T, _c), (nm2, V2, T2, _c2) in zip(got, back):
        bad = "its name changed" if nm != nm2 else files.check(V2, T2, V.max(0) - V.min(0), files.volume(V, T), space)
        if bad:
            out.append((nm, "3MF", bad))
    return out


def _put_back(written: dict, p, V, T) -> None:
    """The triangles of a written piece at their place in the model again: body -> [solids]."""
    m = solid(V, T)
    if m is None:
        return
    m = pj.moved(m, np.linalg.inv(p.turn))
    if len(p.sides) < 2:
        written.setdefault(p.body, []).append(m)
        return
    for c in m.decompose():
        b = max(p.sides, key=lambda e: _shared(c, e[1]))[0]
        written.setdefault(b, []).append(c)


def _on_the_files(res: dict, written: dict) -> list:
    """The room in every joint, measured once more on the triangles as they were written; a joint that touches when the
    printer makes its gaps ``pf.LOSS`` tighter is amber. Returns what is wrong."""
    out = []
    whole = {b: union(ms) for b, ms in written.items()}
    for (m, least, _where), row in zip(recheck(res["made"], whole), res["joints"]):
        if least is None:
            continue
        row["least"], row["tight"] = least, least - pf.LOSS
        if least <= 0.01:
            out.append((row["name"], "STL", "its two sides touch in the files"))
        _amber(row)
    return out


def _no_stop(row: dict, m, bodies: dict) -> None:
    """A joint without its stop at one end (the way in may take it) says so."""
    q = m.link
    if q.hi - q.lo > math.radians(300):
        return
    back = np.linalg.inv(pj.frame(q.origin, q.axis))
    P, C = (pj.moved(bodies[b], back) for b in (q.parent, q.child))
    P = pj.cut_to(P, *(np.array([[-1.0], [1.0]]) * np.append(np.repeat(float(np.abs(np.r_[box_of(C)]).max()) * 1.5 + 1, 2), 1e4)))
    gone = [e for s, e in ((-1, q.lo), (1, q.hi))
            if all((P ^ pj.turned(C, e + s * math.radians(d))).volume() < 0.02 for d in (5, 10, 15))]
    if gone:
        row["note"] = "; ".join(x for x in (row["note"], "nothing stops it at " + " and ".join(
            f"{math.degrees(e):.0f}°" for e in gone) + ": do not turn it further by hand") if x)


def _amber(row: dict) -> None:
    """``warn`` = what the user must know before he prints; empty = the joint is free."""
    if row["least"] is not None and row["least"] - pf.LOSS < 0.02:
        words = f"it touches when the printer makes its gaps {pf.LOSS:g} mm tighter: choose a gap 0.1 mm bigger"
        if words not in row["warn"]:
            row["warn"] = "; ".join(x for x in (row["warn"], words) if x)


def write_set(res: dict, folder: str, say=None) -> dict:
    """The files of ``work``'s result in the empty ``folder``; each read back and checked. The list comes last."""
    from . import print_plate, print_sheet
    say = say or (lambda share, text="": None)
    st = res["settings"]
    os.makedirs(os.path.join(folder, "STL"), exist_ok=True)
    name = files.plain_name(st["name"])
    out, wrong, table = [], [], []
    by_bed: dict = {}
    written: dict = {}
    used: set = set()
    n = len(res["pieces"])
    dens = DENSITY[st["kind"]][0] / 1000.0
    for i, p in enumerate(res["pieces"]):
        if i % 5 == 0:
            say(0.92 + 0.05 * i / max(1, n), f"Writing {i} of {n} pieces")
        V, T = as_mesh(pj.moved(p.solid, p.turn))
        size = V.max(0) - V.min(0)
        f = files.plain_name(p.name)
        i2, first = 1, f
        while f.lower() in used:
            i2 += 1
            f = f"{first} ({i2})"
        used.add(f.lower())
        path = os.path.join("STL", f + ".stl")
        a = V.min(0)
        print_set.add(folder, path, lambda to: files.write_stl(to, V - a, T, p.name))
        back = files.read_stl(os.path.join(folder, path))
        bad = files.check(*back, size, p.solid.volume(), st["space"])
        if p.body >= 0:
            _put_back(written, p, back[0] + a, back[1])
        if not bad and len([c for c in p.solid.decompose() if c.volume() > 0.05]) > max(1, len(p.sides)):
            bad = "it is more than one body"
        if bad:
            wrong.append((p.name, "STL", bad))
        out.append(path)
        by_bed.setdefault(p.plate, []).append((p.name, V, T, files.screen(p.colour)))
        table.append({"name": p.name, "file": path, "plate": p.plate + 1, "size": [round(float(x), 1) for x in size],
                      "grams": round(grams(p.solid, {**st, "infill": 100.0} if p.full else st), 1), "solid": round(p.solid.volume() * dens, 1),
                      "colour": files.hex_colour(files.screen(p.colour)), "into": p.into, "notes": p.notes,
                      "parts": len(p.parts), "order": i + 1})
    for b, got in sorted(by_bed.items()):
        kind = res["bed_names"][b] if b < len(res["bed_names"]) else ""
        path = f"{name} plate {b + 1}" + (f" - {kind}" if kind else "") + ".3mf"
        print_set.add(folder, path, lambda to: files.write_3mf(to, got, f"{st['name']} 1:{st['ratio']:g} plate {b + 1}"))
        wrong += _back_3mf(os.path.join(folder, path), path, got, st["space"])
        out.append(path)
    if st["strip"]:
        got = [(nm, *as_mesh(m.translate((14, 14, 0))), (0.95, 0.6, 0.1)) for nm, m in print_plate.test_set(st, res["made"])]
        path = "Gap test - print this first.3mf"
        print_set.add(folder, path, lambda to: files.write_3mf(to, got, "Gap test"))
        out.append(path)
        wrong += _back_3mf(os.path.join(folder, path), path, got, st["space"])
    say(0.96, "Moving the joints of the written files")
    wrong += _on_the_files(res, written)
    say(0.97, "Drawing the picture sheet")
    path = f"{name} - how to build it.pdf"
    print_set.add(folder, path, lambda to: print_sheet.write(to, res, table))
    out.append(path)
    with open(os.path.join(folder, path), "rb") as fh:
        data = fh.read()
    if not data.startswith(b"%PDF") or b"%%EOF" not in data[-64:]:
        wrong.append((path, "PDF", "it is not whole"))
    listing = {"files": [f.replace(os.sep, "/") for f in out], "name": st["name"], "ratio": st["ratio"], "pieces": table,
               "joints": [{k: v for k, v in j.items() if k != "bought"} for j in res["joints"]],
               "bought": sorted(res["bought"].items()), "notes": [list(x) for x in res["notes"]], "wrong": wrong,
               "beds": res["beds"], "bed_names": res["bed_names"], "times": res["times"], "parts": res["parts"], "printed": res["printed"],
               "seconds": round(res["seconds"], 1), "project": res.get("project", "")}
    return print_set.seal(folder, listing)


# ---- a program of its own ------------------------------------------------------------------------------------------

def save_job(folder: str, job: dict, meshes: list) -> None:
    os.makedirs(folder, exist_ok=True)
    data = {}
    for i, (V, T) in enumerate(meshes):
        data[f"v{i}"], data[f"t{i}"] = np.asarray(V, np.float32), np.asarray(T, np.int32)
    np.savez(os.path.join(folder, MESHES), **data)
    with open(os.path.join(folder, JOB), "w", encoding="utf-8") as fh:
        json.dump({**job, "meshes": len(meshes)}, fh, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o))


def load_job(folder: str) -> tuple:
    with open(os.path.join(folder, JOB), encoding="utf-8") as fh:
        job = json.load(fh)
    with np.load(os.path.join(folder, MESHES)) as z:
        meshes = [(z[f"v{i}"].astype(np.float64), z[f"t{i}"].astype(np.int64)) for i in range(job["meshes"])]
    return job, meshes


def main(argv: list) -> int:
    """``python print_model.py <job folder> <out folder>`` – JSON lines on stdout: {"share", "text"} … {"done": listing}
    or {"error": words}. ``--trial`` in place of the folder: the joints are only tried, nothing is written."""
    def tell(d):
        sys.stdout.write(json.dumps(d, default=float) + "\n")
        sys.stdout.flush()
    try:
        job, meshes = load_job(argv[0])
        say = (lambda share, text="": tell({"share": round(float(share), 4), "text": text}))
        if argv[1] == "--trial":
            tell({"done": trial_words(work(job, meshes, say, trial=True))})
            return 0
        res = work(job, meshes, say)
        got = write_set(res, argv[1], say)                       # an empty folder: the app puts it in its place
        tell({"done": got})
        return 0
    except ValueError as e:
        tell({"error": str(e)})
        return 2
    except MemoryError:
        tell({"error": "the computer's memory is full: choose a bigger scale number or fewer parts"})
        return 2
    except OSError as e:
        from .picture_file import words
        tell({"error": f"its files could not be written ({words(e)})"})
        return 2
    except Exception as e:                                      # noqa: BLE001 – told to the user in words, the rest to the log
        import traceback
        traceback.print_exc()
        tell({"error": f"it stopped by a fault in the app ({type(e).__name__}: {e})"})
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
