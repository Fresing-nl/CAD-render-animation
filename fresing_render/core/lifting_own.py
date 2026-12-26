"""Your own lifting gear (task 0605, Lifting lane O1; study 0505) – plain Python + NumPy, no Blender.

A user's own spreader, lifting beam, lifting frame, yoke or special tool, taken from a model: **where it hangs** (top
points) and **where loads hang from it** (bottom points) are found, it is checked in plain words and kept as an item
of the lifting library (``core/lifting_library.py``, format 1.1) or as a copy inside the project ("Use once"). This
is the core under the "Make lifting gear" window (0606) and the rigging that uses the item (0607).

**The finder** (``propose``) reads only the item's own parts (``Part``: name, place, the importer's round faces
``fr_axes`` / ``fr_axis_faces`` and the mesh). It works **per round face, not per part name** – real gear is welded as
one part and named "Part1":

* a **hole** = a round face that is hollow (its normals point at its axis), a whole circle, level (its axis within 15°
  of level), Ø 12 … 300 mm and plate-like (no longer than 3 x its Ø – a tube's bore is not a hole). Its point is the
  middle of the hole on its axis; its real Ø (``bore``) and the plate's thickness are measured from the face itself.
  At the top quarter of the item's height it is a top point, at the bottom quarter a bottom point, in between a grey
  row ("one click to add").
* a hole a shackle cannot use is a grey row too, never ticked: a **blind** hole or one another part closes (something
  crosses its middle within its length and 0.75 x its radius beyond), a hole with another part's bar in it (a bolt, a
  hinge pin – a part named like a shackle leaves it a lift point), the bore of a **sleeve or bush** (its own part
  round all the way within 1.75 x the hole's radius) and a hole longer than 1.5 x its Ø.
* three or more equal holes of one plate that do not lie on one line are a **bolt pattern**: one grey row, never ticked.
* a **hook** or a **bow** = a round bar bent about a level axis (a torus piece): open at the top and low on the item
  → a bottom point at the bowl's inside bottom; closed over the top and high on the item → a top point at its inside
  top. A bent *tube* is left alone; a bow of a much thinner bar than the item's thickest bow is a handle: not ticked.
* names (HOOK / HAAK / HAKEN, PADEYE / HIJSOOG / ANSCHLAGLASCHE … whole words, English / Dutch / German) only add
  "and its name"; a part named like a lift point in which nothing was found is a grey row.
* several close top holes in one plate (a yoke) are alternatives: the one most nearly over the centre of gravity is
  ticked, the others are **spares**. Four or more equal bottom holes in one level row are **positions**: the pairs
  equally far from the middle, each with its own WLL (an adjustable beam).

A miss ends as a grey row or one click (``picked``), never as a wrong ticked point – what is unsure is not ticked.

**Never a guessed number:** the WLL, a position's WLL, a point's own WLL and the top sling angle limit are empty until
typed. The top sling angle limit is kept as makers' plates and EN-style instructions state it: **the largest angle of
a top sling to the plumb** (β, "sling to vertical … or less"); US plates give the same limit from the level ("base to
sling … or more") – ``from_level`` turns one into the other.

Units: world and item coordinates in m, WLL and masses in t (as the library file), angles in degrees.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import os
import re
import unicodedata
from dataclasses import dataclass, field
from typing import NamedTuple

import numpy as np

from . import lifting_load as LD
from . import units_text as ut

# ---------------------------------------------------------------------------------------------------------------------
# Words and limits

# whole words, English / Dutch / German (CLAUDE.md 8: a keyword is checked against all three languages)
HOOK_WORDS = ("HOOK", "HOOKS", "HAAK", "HAKEN", "HIJSHAAK", "LASTHAKEN", "KRANHAKEN", "LASHAAK")
EYE_WORDS = ("PADEYE", "PAD EYE", "LIFTING EYE", "LIFTING LUG", "LUG", "EYE", "OOG", "HIJSOOG", "OGEN", "OESE", "OSE",
             "ANSCHLAGOESE", "ANSCHLAGOSE", "LASCHE", "ANSCHLAGLASCHE", "ANSCHLAGPUNKT", "LIFT POINT",
             "LIFTING POINT", "HIJSPUNT", "SHACKLE", "SLUITING", "SCHAKEL", "SCHAEKEL")
# a part of this name sitting in a hole leaves the hole a lift point (anything else in it: a bolt, a hinge pin)
SHACKLE_WORDS = ("SHACKLE", "SHACKLES", "BOW SHACKLE", "D SHACKLE", "SLUITING", "HARPSLUITING", "D SLUITING",
                 "SCHAKEL", "SCHAEKEL", "HARP")
# names a CAD program gives by itself: they say nothing, so a point is called "A", "B" … instead
DEFAULT_NAME = re.compile(r"^(PART|BODY|SOLID|COMPONENT|EXTRUDE|EXTRUSION|FEATURE|SHAPE|OBJECT|VOLUMENKOERPER|"
                          r"KOERPER|BAUTEIL|TEIL|ONDERDEEL|LICHAAM|ASSEMBLY|BAUGRUPPE|SAMENSTELLING)[ _\-.:]*\d*$")

HOLE_MIN, HOLE_MAX = 0.006, 0.150        # m, a hole's radius: Ø 12 … 300 mm (shackle pins 7 … 250 mm)
LEVEL = math.radians(15.0)               # an axis within 15° of level
BAND = 0.25                              # the top / bottom quarter of the item's height
PLATE_MAX = 3.0                          # a hole is at most 3 x its Ø long – longer is a tube's bore
PLATE_MIN = 0.002                        # m: thinner is a sheet's edge
WHOLE = 0.85                             # of a full turn: a hole goes all the way round
FORK = 3.0                               # two cheeks on one axis less than 3 x Ø apart are one point (a fork)
CLOSE_ROW = 10.0                         # top holes of one plate less than 10 x Ø apart are alternatives (a yoke)
LONG = 1.5                               # … and ticked only up to 1.5 x its Ø long (a lift point's plate is thinner)
SLEEVE = 1.75                            # a round outside within 1.75 x the hole's radius all round it: a sleeve, a bush
CLEAR = 0.75                             # a hole is free this many radii beyond both its ends, or it is blind / closed
BOW_THIN = 0.7                           # a bow of a bar thinner than 0.7 x the thickest bow's is a handle
BAR_MIN = 0.008                          # m: a bow's or hook's bar is at least Ø 16 mm
BOW_SLIM = 6.0                           # … and its bend at most 6 x the bar's radius (a handrail is slimmer)
ARC_MIN = math.radians(120.0)            # a bow / bowl goes at least 120° round
TILT_SAYS = 2.0                          # degrees: an empty item hanging more tilted than this is said
OFF_SAYS = 0.1                           # m: the CoG this far off the middle of several top points is said
KINDS = {                                # the four kinds of pick 4: (library kind, ``rigging.tool``, words)
    "SPREADER": ("spreader_beam", "", "Spreader / lifting beam"),
    "FRAME": ("lifting_frame", "", "Lifting frame"),
    "YOKE": ("lifting_tool", "yoke", "Yoke"),
    "TOOL": ("lifting_tool", "special", "Special tool"),
}
RED, AMBER, NOTE = "red", "amber", "note"
SOURCE = "made with Make lifting gear"
PROJECT = "project:"                     # a load's spreader / a set node's ref to a copy kept in the project
COPY_FORMAT, COPY_VERSION = "fresing-own-gear", 1


class OwnError(ValueError):
    """A refusal, in plain words."""


@functools.lru_cache(maxsize=4096)
def _fold(name: str) -> str:
    """A name as upper-case ASCII words between spaces: accents folded (Ö → O and OE both match), a name read with
    the wrong code page ("Ã–SE") put right first."""
    s = str(name)
    try:
        s = s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    s = s.upper()
    two = s.replace("Ä", "AE").replace("Ö", "OE").replace("Ü", "UE").replace("ß", "SS")
    one = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return " " + re.sub(r"[^A-Z0-9]+", " ", one) + "  " + re.sub(r"[^A-Z0-9]+", " ", two) + " "


def named(name: str, words) -> bool:
    w = _fold(name)
    return any(f" {x} " in w for x in words)


def is_default_name(name: str) -> bool:
    """A name the CAD program gave by itself ("Part1", "Body3", "Component7")."""
    w = _fold(name).split("  ")[0].strip()
    return bool(DEFAULT_NAME.match(w)) or not w


def _number(x) -> bool:
    """A real, finite number (a whole number too large for a float is none)."""
    try:
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    except OverflowError:
        return False


def _positive(x) -> bool:
    return _number(x) and x > 0


def from_level(alpha: float) -> float:
    """A sling angle given from the level (US plates: "base to sling") as the angle to the plumb, and back."""
    return 90.0 - float(alpha)


def angle_words(beta: float) -> str:
    return f"{ut.angle(beta)} from the plumb ({ut.angle(from_level(beta))} from the level)"


def tonnes(t: float) -> str:
    return ut.t(t, sig=3) if t < 100 else ut.t(t, 0)


# ---------------------------------------------------------------------------------------------------------------------
# What the finder reads

@dataclass
class Part:
    """One part of the item. ``M``: its own frame → world (4 x 4, m). ``axes``: the importer's round faces, rows of
    origin (3), direction (3), radius in the part's frame (``fr_axes``). ``points`` / ``triangles``: its mesh in its own
    frame; ``axis_faces``: rows of first triangle, triangle count, axis index (``fr_axis_faces``). ``lo`` / ``hi``: its
    world box (worked out from the mesh when left out). Without a mesh only the axes are read (less sure)."""
    name: str
    M: np.ndarray = None
    axes: np.ndarray = None
    lo: np.ndarray = None
    hi: np.ndarray = None
    points: np.ndarray = None
    triangles: np.ndarray = None
    axis_faces: np.ndarray = None
    material: str = ""
    uid: str = ""
    boxed: bool = True               # False: no mesh and no box handed over – where the part lies is not known

    def __post_init__(self):
        self.M = np.eye(4) if self.M is None else np.asarray(self.M, float).reshape(4, 4)
        self.axes = np.zeros((0, 7)) if self.axes is None else np.asarray(self.axes, float).reshape(-1, 7)
        if self.points is not None:
            self.points = np.asarray(self.points).reshape(-1, 3)
            self.triangles = (np.zeros((0, 3), np.int64) if self.triangles is None
                              else np.asarray(self.triangles).reshape(-1, 3))
        self.axis_faces = (np.zeros((0, 3), np.int64) if self.axis_faces is None
                           else np.asarray(self.axis_faces, np.int64).reshape(-1, 3))
        if self.lo is None or self.hi is None:
            if self.points is not None and len(self.points):
                a, b = self.points.min(axis=0).astype(float), self.points.max(axis=0).astype(float)
                c = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
                w = c @ self.M[:3, :3].T + self.M[:3, 3]
                self.lo, self.hi = w.min(axis=0), w.max(axis=0)
            else:
                self.lo = self.hi = self.M[:3, 3].copy()
                self.boxed = False
        self.lo, self.hi = np.asarray(self.lo, float), np.asarray(self.hi, float)

    @property
    def has_mesh(self) -> bool:
        return self.points is not None and len(self.points) > 0 and len(self.triangles) > 0


def parts_from_cache(folder: str) -> list:
    """The parts of a STEP as the importer's cache holds them (``tree.json`` + ``meshes.npz``, written by
    ``importer/step_reader.read_step``): one ``Part`` per placed part, in the model's coordinates (m)."""
    with open(os.path.join(folder, "tree.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    arrays = np.load(os.path.join(folder, "meshes.npz"))
    nodes = info["nodes"]
    world = []
    for n in nodes:
        m = np.array(n.get("matrix") or np.eye(4), float).reshape(4, 4)
        world.append(m if n["parent"] < 0 else world[n["parent"]] @ m)
    out = []
    kept: dict = {}
    for n, W in zip(nodes, world):
        if n["kind"] != "part" or n.get("mesh", -1) < 0:
            continue
        mid = n["mesh"]
        if mid not in kept:
            meta = info["meshes"][mid]
            kept[mid] = (arrays[f"p{mid}"] if f"p{mid}" in arrays else None,
                         arrays[f"t{mid}"] if f"t{mid}" in arrays else None,
                         np.asarray(meta.get("axes") or [], float).reshape(-1, 7),
                         np.asarray(meta.get("axis_faces") or [], np.int64).reshape(-1, 3))
        p, t, ax, af = kept[mid]
        out.append(Part(str(n["name"]), W, ax, points=p, triangles=t, axis_faces=af,
                        material=str(n.get("material") or ""), uid=str(n.get("uid", ""))))
    return out


def model_name(folder: str) -> str:
    """The name of a STEP's top assembly as the cache holds it (the item's proposed name)."""
    with open(os.path.join(folder, "tree.json"), encoding="utf-8") as fh:
        nodes = json.load(fh)["nodes"]
    return str(nodes[0]["name"]) if nodes else ""


# ---------------------------------------------------------------------------------------------------------------------
# Points

@dataclass
class Point:
    """A point of the item: where it hangs ("top") or where a load hangs from it ("bottom"); ``where`` "" = a grey
    row not placed yet. ``sure``: ticked. ``bore`` / ``plate``: the hole's real Ø and the plate's thickness (m) where
    the faces were read, else None. ``wll``: the point's own (t), None = the item's."""
    p: tuple
    where: str
    part: str
    why: str
    sure: bool = True
    kind: str = "hole"               # hole | hook | bow | named | pattern | picked
    wll: float | None = None
    bore: float | None = None
    plate: float | None = None
    axis: tuple | None = None
    count: int = 1                   # a grey row may stand for several equal holes
    row: int = -1                    # holes of one row share a number (-1: none)
    spare: bool = False              # another hole of a yoke's plate: not used, kept as a spare
    level: bool = True               # its row runs level (a row of positions)
    name: str = ""                   # "PADEYE TOP", "A", "Top 2" – set by ``name_points``

    @property
    def label(self) -> str:
        return self.name or self.part


@dataclass
class Position:
    """Bottom points used together (an adjustable beam's hole pair), with their own WLL (t, None = the item's) and,
    where the plate gives one per position, their own top sling angle limit."""
    name: str
    bottom: list                     # indexes into the item's ``bottom``
    wll: float | None = None
    top_sling_angle_max: float | None = None


@dataclass
class Proposal:
    top: list = field(default_factory=list)
    bottom: list = field(default_factory=list)
    left_out: list = field(default_factory=list)      # grey rows: one click to add
    positions: list = field(default_factory=list)
    lo: np.ndarray = None
    hi: np.ndarray = None


class Check(NamedTuple):
    level: str        # "red" refuses Use once / Save, "amber" is said, "note" is grey
    words: str
    id: str = ""


def refuses(checks) -> bool:
    return any(c[0] == RED for c in checks)


# ---------------------------------------------------------------------------------------------------------------------
# The round faces of all parts, measured at once

def _mesh_key(pt: Part) -> tuple:
    """The same for every part that holds the same mesh arrays (the same memory): a mesh placed several times."""
    return (pt.points.__array_interface__["data"][0], pt.points.shape, pt.points.strides,
            pt.triangles.__array_interface__["data"][0], pt.triangles.shape, pt.triangles.strides)



def _round_faces(parts: list) -> dict | None:
    """Every round face about a level axis of every part with a mesh, measured in world coordinates: per face its
    part, axis (origin, direction), the distances of its points from the axis (lo, hi), its length along the axis
    (t0, t1), area, how hollow it is (-1 a hole … +1 an outside), the mean outward direction of its surface, and how
    ρ goes with t. A mesh placed several times (four equal hooks, eight shackles) is measured once, in its own
    coordinates, and its numbers are carried to every place."""
    todo: dict = {}                                         # (mesh, faces read) -> its place in the lists below
    V, cnts, fo, fd = [], [], [], []
    use = []                                                # per placed part: (part, first face, faces, R, t, scale)
    nf = 0
    sin_level = math.sin(LEVEL)
    for ip, pt in enumerate(parts):
        af = pt.axis_faces
        if not pt.has_mesh or not len(af) or not len(pt.axes):
            continue
        af = af[(af[:, 1] > 0) & (af[:, 2] >= 0) & (af[:, 2] < len(pt.axes)) & (af[:, 0] >= 0)
                & (af[:, 0] + af[:, 1] <= len(pt.triangles))]
        if not len(af):
            continue
        R, t = pt.M[:3, :3], pt.M[:3, 3]
        dw = pt.axes[af[:, 2], 3:6] @ R.T                   # only faces about a level axis are read at all
        af = af[np.abs(dw[:, 2]) <= sin_level * np.maximum(np.sqrt(np.einsum("ij,ij->i", dw, dw)), 1e-12)]
        if not len(af):
            continue
        G = R @ R.T
        scale = math.sqrt(max(float(G[0, 0] + G[1, 1] + G[2, 2]) / 3.0, 1e-30))
        rigid = bool(np.abs(G - np.eye(3) * scale * scale).max() <= 1e-6 * scale * scale)
        key = _mesh_key(pt) + (af.tobytes(),) if rigid else (ip,)
        at = todo.get(key)
        if at is None:
            cnt = af[:, 1]
            first = np.cumsum(cnt) - cnt
            idx = np.repeat(af[:, 0] - first, cnt) + np.arange(int(cnt.sum()))
            pts = pt.points.astype(float)
            ax = pt.axes[af[:, 2]]
            if rigid:
                fo.append(ax[:, 0:3])
                fd.append(ax[:, 3:6])
            else:                                           # sheared or squeezed: measured where it stands
                pts = pts @ R.T + t
                fo.append(ax[:, 0:3] @ R.T + t)
                fd.append(ax[:, 3:6] @ R.T)
            tri = pt.triangles[idx]
            if not rigid and float(np.linalg.det(R)) < 0:   # mirrored: its faces would read inside out
                tri = tri[:, ::-1]
            V.append(np.take(pts, tri.ravel(), axis=0))    # corners, three per triangle
            cnts.append(cnt)
            at = todo[key] = nf
            nf += len(af)
        use.append((ip, at, af[:, 2], R if rigid else None, t, scale))
    if not V:
        return None
    V, cnt = np.concatenate(V), np.concatenate(cnts)
    o, d = np.concatenate(fo), np.concatenate(fd)
    d = d / np.maximum(np.sqrt(np.einsum("ij,ij->i", d, d)), 1e-12)[:, None]
    starts = np.cumsum(cnt) - cnt                           # first triangle of each face
    dt = np.repeat(d, cnt, axis=0)                          # per triangle
    rel = (V - np.repeat(o, 3 * cnt, axis=0)).reshape(-1, 3, 3)
    t3 = np.einsum("kij,kj->ki", rel, dt)                   # along the axis, per corner
    rho3 = np.sqrt(np.maximum(np.einsum("kij,kij->ki", rel, rel) - t3 * t3, 0.0))       # from the axis
    e1, e2 = rel[:, 1] - rel[:, 0], rel[:, 2] - rel[:, 0]
    n = np.empty_like(e1)
    n[:, 0] = e1[:, 1] * e2[:, 2] - e1[:, 2] * e2[:, 1]
    n[:, 1] = e1[:, 2] * e2[:, 0] - e1[:, 0] * e2[:, 2]
    n[:, 2] = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    area = 0.5 * np.sqrt(np.einsum("ij,ij->i", n, n))
    ts = t3[:, 0] + t3[:, 1] + t3[:, 2]
    vc = rel[:, 0] + rel[:, 1] + rel[:, 2] - ts[:, None] * dt                    # outward at the triangle's middle
    vhat = vc / np.maximum(np.sqrt(np.einsum("ij,ij->i", vc, vc)), 1e-12)[:, None]
    s = np.einsum("ij,ij->i", n, vhat) * 0.5              # area x cos(normal, outward)
    rc, tc = (rho3[:, 0] + rho3[:, 1] + rho3[:, 2]) / 3.0, ts / 3.0
    A = np.maximum(np.add.reduceat(area, starts), 1e-18)
    rm = np.add.reduceat(area * rc, starts) / A
    tm = np.add.reduceat(area * tc, starts) / A
    drc, dtc = rc - np.repeat(rm, cnt), tc - np.repeat(tm, cnt)
    srr = np.add.reduceat(area * drc * drc, starts)
    stt = np.add.reduceat(area * dtc * dtc, starts)
    srt = np.add.reduceat(area * drc * dtc, starts)
    s3, rho, tt = 3 * starts, rho3.ravel(), t3.ravel()
    lo, hi = np.minimum.reduceat(rho, s3), np.maximum.reduceat(rho, s3)
    t0, t1 = np.minimum.reduceat(tt, s3), np.maximum.reduceat(tt, s3)
    hollow = np.add.reduceat(s, starts) / A
    m = np.add.reduceat(area[:, None] * vhat, starts, axis=0) / A[:, None]
    corr = srt / np.sqrt(np.maximum(srr * stt, 1e-30))
    # every placed part takes its mesh's numbers to its own place
    sel = np.concatenate([np.arange(at, at + len(ax)) for _ip, at, ax, _R, _t, _s in use])
    sc = np.concatenate([np.full(len(ax), sc) for _ip, _at, ax, _R, _t, sc in use])
    ow, dw, mw = o[sel].copy(), d[sel].copy(), m[sel].copy()
    k = 0
    for _ip, _at, ax, R, t, scl in use:
        if R is not None:
            q = slice(k, k + len(ax))
            ow[q] = ow[q] @ R.T + t
            dw[q] = dw[q] @ (R.T / scl)
            mw[q] = mw[q] @ (R.T / scl)
        else:
            sc[k:k + len(ax)] = 1.0
        k += len(ax)
    return {
        "part": np.concatenate([np.full(len(ax), ip) for ip, _at, ax, _R, _t, _s in use]),
        "axis": np.concatenate([ax for _ip, _at, ax, _R, _t, _s in use]),
        "o": ow, "d": dw, "A": A[sel] * sc * sc, "lo": lo[sel] * sc, "hi": hi[sel] * sc,
        "t0": t0[sel] * sc, "t1": t1[sel] * sc, "hollow": hollow[sel], "m": mw, "corr": corr[sel],
    }


def _union(intervals: list) -> tuple:
    """(covered length, [merged intervals]) of [(a, b)]."""
    out = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1] + 1e-6:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return sum(b - a for a, b in out), out


def _item_box(parts: list):
    lo = np.min([p.lo for p in parts], axis=0)
    hi = np.max([p.hi for p in parts], axis=0)
    return lo, hi


def box_centre(parts: list) -> np.ndarray:
    """The parts' boxes' centre weighted by their volume – a first guess of the centre of gravity."""
    w = np.array([max(float(np.prod(np.maximum(p.hi - p.lo, 1e-4))), 1e-12) for p in parts])
    c = np.array([(p.lo + p.hi) / 2 for p in parts])
    return (c * w[:, None]).sum(axis=0) / w.sum()


def _candidates(parts: list) -> tuple:
    """(holes, open seats, bars) read from the round faces: dicts with world numbers."""
    F = _round_faces(parts)
    holes, seats, bars = [], [], []
    if F is None:
        return holes, seats, bars
    level = np.abs(F["d"][:, 2]) <= math.sin(LEVEL)
    r = 0.5 * (F["lo"] + F["hi"])
    spread = F["hi"] - F["lo"]
    L = F["t1"] - F["t0"]
    cyl = spread <= np.maximum(0.04 * r, 0.0004)
    is_hole = level & cyl & (F["hollow"] < -0.5) & (r >= HOLE_MIN) & (r <= HOLE_MAX)
    torus = (level & ~cyl & (spread >= 2 * BAR_MIN) & (F["lo"] >= 0.3 * F["hi"]) & (np.abs(F["corr"]) < 0.5)
             & (np.abs(L - spread) <= 0.2 * spread))
    # --- holes: the hollow cylinder faces of one part on one axis, of one radius, cut where the plate ends
    groups: dict = {}
    for i in np.flatnonzero(is_hole):
        groups.setdefault((int(F["part"][i]), int(F["axis"][i])), []).append(int(i))
    for (ip, _ia), ids in groups.items():
        ids.sort(key=lambda i: r[i])
        while ids:
            r0 = r[ids[0]]
            same = [i for i in ids if abs(r[i] - r0) <= 0.03 * r0 + 0.0002]
            ids = [i for i in ids if i not in same]
            _, spans = _union([(float(F["t0"][i]), float(F["t1"][i])) for i in same])
            # cheeks of one fork belong together, lugs far apart on one line do not
            merged = [[spans[0]]]
            for sp in spans[1:]:
                if sp[0] - merged[-1][-1][1] <= FORK * 2 * r0:
                    merged[-1].append(sp)
                else:
                    merged.append([sp])
            for cl in merged:
                a, b = cl[0][0], cl[-1][1]
                mine = [i for i in same if F["t0"][i] >= a - 1e-6 and F["t1"][i] <= b + 1e-6]
                rr = float(np.average([r[i] for i in mine], weights=[F["A"][i] for i in mine]))
                covered = sum(y - x for x, y in cl)
                turn = float(sum(F["A"][i] for i in mine)) / max(rr * covered, 1e-12)          # radians round
                o, d = F["o"][mine[0]], F["d"][mine[0]]
                m = np.sum([F["m"][i] * F["A"][i] for i in mine], axis=0)
                row = {"part": ip, "p": o + d * (a + b) / 2, "d": d, "r": rr, "plate": covered, "span": b - a,
                       "turn": turn, "m": m / max(float(np.linalg.norm(m)), 1e-12), "fork": len(cl) > 1}
                if covered < PLATE_MIN or covered > PLATE_MAX * 2 * rr:
                    continue
                if turn >= WHOLE * 2 * math.pi:
                    row.update(o=o, a=a, b=b)
                    holes.append(row)
                else:
                    seats.append(row)
    # --- what sits in a hole or lies round it: the round OUTSIDES on the hole's own line
    pins = np.flatnonzero(level & cyl & (F["hollow"] > 0.5))
    if len(pins) and holes:
        po, pd, pr, pp = F["o"][pins], F["d"][pins], r[pins], F["part"][pins]
        pt0, pt1, pA = F["t0"][pins], F["t1"][pins], F["A"][pins]
        for h in holes:
            along = pd @ h["d"]
            rel = po - h["o"]
            s0 = rel @ h["d"]
            off = rel - np.outer(s0, h["d"])                # the pin's line from the hole's, at the hole's origin
            dist = np.sqrt(np.einsum("ij,ij->i", off, off))
            e0, e1 = s0 + along * pt0, s0 + along * pt1
            lo_, hi_ = np.minimum(e0, e1), np.maximum(e0, e1)
            over = np.minimum(hi_, h["b"]) - np.maximum(lo_, h["a"])
            same_line = np.abs(along) > 0.999
            # another part's round bar in the hole: a bolt, a pin, a shackle
            inn = (same_line & (pp != h["part"]) & (pr <= 1.02 * h["r"]) & (over > min(0.001, 0.25 * h["plate"]))
                   & (dist <= np.maximum(h["r"] - pr, 0.0) + 0.1 * h["r"] + 0.0005))
            if inn.any():
                h["inside"] = int(pp[np.flatnonzero(inn)[np.argmax(pr[inn])]])
            # the hole's own part round all the way close about it: a sleeve, a bush, a pipe
            own = (same_line & (pp == h["part"]) & (pr > 1.02 * h["r"]) & (pr <= SLEEVE * h["r"])
                   & (dist <= 0.05 * h["r"] + 0.0002) & (over > 0))
            if own.any():
                k = np.flatnonzero(own)
                Rm = float(pr[k].min())
                k = k[pr[k] <= 1.03 * Rm + 0.0002]
                turn = float(pA[k].sum()) / max(Rm * float(np.maximum(hi_[k] - lo_[k], 1e-9).max()), 1e-12)
                covered_by = float(np.clip(over[k], 0.0, None).max())
                if turn >= WHOLE * 2 * math.pi and covered_by >= 0.8 * h["plate"]:
                    h["sleeve"] = Rm
    # --- bars bent about a level axis: hooks' bowls, bows, rings
    groups = {}
    for i in np.flatnonzero(torus):
        groups.setdefault((int(F["part"][i]), int(F["axis"][i])), []).append(int(i))
    for (ip, _ia), ids in groups.items():
        Rs = [r[i] for i in ids]
        bs = [spread[i] / 2 for i in ids]
        if max(bs) - min(bs) > 0.1 * max(bs) and max(Rs) - min(Rs) < 0.05 * max(Rs):
            continue                                         # two skins about one middle line: a bent tube
        A = float(sum(F["A"][i] for i in ids))
        R0 = float(np.average(Rs, weights=[F["A"][i] for i in ids]))
        b0 = float(np.average(bs, weights=[F["A"][i] for i in ids]))
        m = np.sum([F["m"][i] * F["A"][i] for i in ids], axis=0)
        o, d = F["o"][ids[0]], F["d"][ids[0]]
        tmid = 0.5 * (min(F["t0"][i] for i in ids) + max(F["t1"][i] for i in ids))
        bars.append({"part": ip, "o": o + d * tmid, "d": d, "R": R0, "bar": b0,
                     "inner": float(min(F["lo"][i] for i in ids)),
                     "turn": A / max(2 * math.pi * b0 * R0, 1e-12),
                     "m": m / max(float(np.linalg.norm(m)), 1e-12), "even": float(np.linalg.norm(m)) / A})
    return holes, seats, bars


def _crossed(pt: Part, A: np.ndarray, B: np.ndarray, kept: dict) -> bool:
    """Does the part's surface cross one of the straight pieces A[k] → B[k] (world)? Read in the part's own
    coordinates; ``kept`` holds each mesh's triangle boxes (a mesh placed many times: once)."""
    if not pt.has_mesh:
        return False
    try:
        Mi = np.linalg.inv(pt.M)
    except np.linalg.LinAlgError:
        return False
    a, b = A @ Mi[:3, :3].T + Mi[:3, 3], B @ Mi[:3, :3].T + Mi[:3, 3]
    key = _mesh_key(pt)
    got = kept.get(key)
    if got is None:
        P = np.asarray(pt.points, float)
        T = np.asarray(pt.triangles, np.int64)
        T = T[(T >= 0).all(axis=1) & (T < len(P)).all(axis=1)]
        C = P[T]                                            # triangles x corners x 3
        got = kept[key] = (C, C.min(axis=1), C.max(axis=1))
    C, tlo, thi = got
    lo, hi = np.minimum(a, b).min(axis=0), np.maximum(a, b).max(axis=0)
    pad = 1e-9 + 1e-6 * float(np.abs(hi - lo).max())
    near = np.flatnonzero((thi >= lo - pad).all(axis=1) & (tlo <= hi + pad).all(axis=1))
    if not len(near):
        return False
    v0 = C[near, 0]
    e1, e2 = C[near, 1] - v0, C[near, 2] - v0
    for k in range(len(a)):
        d = b[k] - a[k]
        pv = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, pv)
        ok = np.abs(det) > 1e-30
        inv = 1.0 / np.where(ok, det, 1.0)
        tv = a[k] - v0
        u = np.einsum("ij,ij->i", tv, pv) * inv
        qv = np.cross(tv, e1)
        v = (qv @ d) * inv
        t = np.einsum("ij,ij->i", e2, qv) * inv
        if bool((ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t >= 0.0) & (t <= 1.0)).any()):
            return True
    return False


def _closed(parts: list, h: dict, kept: dict, boxes: tuple):
    """A hole a shackle cannot go through: the index of the part whose surface crosses the hole's middle within its
    length and ``CLEAR`` radii beyond both ends (its own part: a blind hole; another: a plate or a bolt's end closes
    it), else None. Five lines are tried: the hole's own and four beside it."""
    d, r = h["d"], h["r"]
    m = max(CLEAR * r, 0.002)
    x = np.cross(d, (0.0, 0.0, 1.0))
    n = float(np.linalg.norm(x))
    x = x / n if n > 1e-9 else np.array([1.0, 0.0, 0.0])
    y = np.cross(d, x)
    offs = np.array([(0.0, 0.0), (0.35, 0.0), (-0.35, 0.0), (0.0, 0.35), (0.0, -0.35)]) * r
    mid = h["o"] + offs[:, :1] * x + offs[:, 1:] * y
    A, B = mid + d * (h["a"] - m), mid + d * (h["b"] + m)
    lo, hi = np.minimum(A, B).min(axis=0), np.maximum(A, B).max(axis=0)
    if _crossed(parts[h["part"]], A, B, kept):
        return h["part"]
    for ip in np.flatnonzero((boxes[1] >= lo).all(axis=1) & (boxes[0] <= hi).all(axis=1)):
        if ip != h["part"] and _crossed(parts[int(ip)], A, B, kept):
            return int(ip)
    return None


def _mm(x: float) -> str:
    """A size (m) in the user's Sizes unit, with its word ("Ø{_mm(d)}": "Ø25 mm" in Metric)."""
    return ut.mm(x, 0)


def _rows(holes: list) -> None:
    """Mark the holes of one plate: ``group`` = equal holes in one plane; ``pattern`` True when three or more of them
    do not lie on one line (a bolted joint); ``line`` = (group number, level?) for holes on one line."""
    used = [False] * len(holes)
    g = 0
    for i, h in enumerate(holes):
        if used[i]:
            continue
        mine = [i]
        for j in range(i + 1, len(holes)):
            k = holes[j]
            if used[j] or abs(float(h["d"] @ k["d"])) < 0.999 or abs(k["r"] - h["r"]) > 0.03 * h["r"] + 0.0002:
                continue
            if abs(float((k["p"] - h["p"]) @ h["d"])) <= max(h["plate"], k["plate"], 0.005):
                mine.append(j)
        for j in mine:
            used[j] = True
        line, pattern = True, False
        if len(mine) >= 3:
            c = np.array([holes[j]["p"] for j in mine])
            sv = np.linalg.svd(c - c.mean(axis=0), compute_uv=False)
            line = sv[1] <= 0.02 * sv[0] + 1e-4
            pattern = not line
        level = True
        if len(mine) >= 2:
            c = np.array([holes[j]["p"] for j in mine])
            v = c[np.argmax(c @ (c[-1] - c[0]))] - c[np.argmin(c @ (c[-1] - c[0]))]
            level = abs(v[2]) <= math.sin(LEVEL) * max(float(np.linalg.norm(v)), 1e-9)
        for j in mine:
            holes[j].update(group=g, n=len(mine), pattern=pattern, line=line and len(mine) >= 2, level=level)
        g += 1


def propose(parts: list, cog=None, up=None) -> Proposal:
    """The item's top points, bottom points and grey rows from its own parts (see the module's text). ``cog``: its
    centre of gravity (world, m) – ``mass_cog`` gives it; without one the parts' boxes are used. ``up``: the direction
    that is up in the parts' coordinates when it is not +z (a model drawn Y up: ``(0, 1, 0)``)."""
    if not parts:
        return Proposal()
    Q = _up_turn(up)
    if Q is not None:
        Q4 = np.eye(4)
        Q4[:3, :3] = Q
        turned = []
        for p in parts:
            c = np.array([[x, y, z] for x in (p.lo[0], p.hi[0]) for y in (p.lo[1], p.hi[1])
                          for z in (p.lo[2], p.hi[2])]) @ Q.T
            turned.append(Part(p.name, Q4 @ p.M, p.axes, c.min(axis=0), c.max(axis=0), p.points, p.triangles,
                               p.axis_faces, p.material, p.uid, p.boxed))
        parts = turned
        if cog is not None:
            cog = Q @ np.asarray(cog, float)
    lo, hi = _item_box(parts)
    H = float(hi[2] - lo[2])
    z_top, z_bot = hi[2] - BAND * H, lo[2] + BAND * H
    cog = box_centre(parts) if cog is None else np.asarray(cog, float)
    out = Proposal(lo=lo, hi=hi)

    def band(z: float) -> str:
        return "top" if z >= z_top else "bottom" if z <= z_bot else ""

    holes, seats, bars = _candidates(parts)
    _rows(holes)
    found_in = set()
    patterns: dict = {}
    kept: dict = {}
    boxes = (np.array([p.lo for p in parts]), np.array([p.hi for p in parts]))
    for h in holes:
        pt = parts[h["part"]]
        eye = named(pt.name, EYE_WORDS)
        size = f"Ø{_mm(2 * h['r'])}"
        if h["pattern"]:
            patterns.setdefault(h["group"], []).append(h)
            found_in.add(h["part"])
            continue
        where = band(float(h["p"][2]))
        doubt = ""
        if where:                                           # would be ticked: is it a hole a shackle goes in?
            inside = h.get("inside")
            shackle = inside is not None and named(parts[inside].name, SHACKLE_WORDS)
            shut = None if shackle else _closed(parts, h, kept, boxes)
            if shut == h["part"]:
                doubt = "a blind hole: it does not go through"
            elif inside is not None and not shackle:
                doubt = f"'{parts[inside].name}' sits in it: a bolt or a hinge pin"
            elif shut is not None:
                doubt = f"'{parts[shut].name}' closes it"
            elif h.get("sleeve"):
                doubt = f"the bore of a sleeve or bush (Ø{_mm(2 * h['sleeve'])} outside)"
            elif h["plate"] > LONG * 2 * h["r"]:
                doubt = f"{_mm(h['plate'])} long: a bush or a tube's bore rather than a plate's hole"
        why = (f"a round hole {size} with a level axis in a {_mm(h['plate'])} plate"
               + (" (a fork: two cheeks)" if h["fork"] else "") + (" and its name" if eye else ""))
        P = Point(tuple(float(x) for x in h["p"]), where, pt.name, why, sure=bool(where), kind="hole",
                  bore=2 * h["r"], plate=h["plate"], axis=tuple(float(x) for x in h["d"]),
                  row=h["group"] if h["line"] else -1, level=bool(h["level"]))
        found_in.add(h["part"])
        if not where:
            P.why = f"a round hole {size} at mid height – not at the top or the bottom"
            out.left_out.append(P)
        elif doubt:
            P.sure, P.row = False, -1
            P.why = f"a round hole {size} – {doubt}. Tick it if a shackle goes here"
            out.left_out.append(P)
        else:
            (out.top if where == "top" else out.bottom).append(P)
    for hs in patterns.values():
        hs.sort(key=lambda h: (parts[h["part"]].name, tuple(round(float(x), 5) for x in h["p"])))
        pt = parts[hs[0]["part"]]
        c = np.mean([h["p"] for h in hs], axis=0)
        out.left_out.append(Point(tuple(float(x) for x in c), "", pt.name,
                                  f"{len(hs)} equal holes Ø{_mm(2 * hs[0]['r'])} in a pattern – a bolted joint, "
                                  f"not lift points", sure=False, kind="pattern", count=len(hs),
                                  bore=2 * hs[0]["r"], plate=hs[0]["plate"]))
    bows = []
    for b in bars:
        pt = parts[b["part"]]
        hookname, eye = named(pt.name, HOOK_WORDS), named(pt.name, EYE_WORDS)
        ring = b["turn"] >= WHOLE * 2 * math.pi
        if b["turn"] < ARC_MIN:
            continue
        down = ring or b["m"][2] < -0.3
        upw = ring or b["m"][2] > 0.3
        thick = b["bar"] >= BAR_MIN and b["R"] <= BOW_SLIM * b["bar"]
        z = np.array([0.0, 0.0, 1.0])
        zp = z - b["d"] * float(z @ b["d"])
        zp /= max(float(np.linalg.norm(zp)), 1e-12)
        low, high = b["o"] - zp * b["inner"], b["o"] + zp * b["inner"]
        bar = f"Ø{_mm(2 * b['bar'])} bar"
        if down and band(float(low[2])) == "bottom":
            why = (("a ring" if ring else "a hook: a bowl") + f" of {bar}, open at the top"
                   * (not ring) + (" and its name" if hookname or eye else ""))
            out.bottom.append(Point(tuple(float(x) for x in low), "bottom", pt.name, why,
                                    sure=bool(thick or hookname or eye), kind="hook",
                                    axis=tuple(float(x) for x in b["d"])))
            found_in.add(b["part"])
        elif upw and band(float(high[2])) == "top":
            why = ("a ring" if ring else "a bow") + f" of {bar} over the top" + (" and its name" if eye else "")
            out.top.append(Point(tuple(float(x) for x in high), "top", pt.name, why, sure=bool(thick or eye),
                                 kind="bow", axis=tuple(float(x) for x in b["d"])))
            bows.append((out.top[-1], b["bar"]))
            found_in.add(b["part"])
    for s in seats:                                         # an open round seat: a plate hook's bowl
        pt = parts[s["part"]]
        if s["turn"] < ARC_MIN or s["m"][2] < 0.3:          # the surface must lie under the axis: outward = down
            continue
        low = s["p"] - np.array([0.0, 0.0, 1.0]) * s["r"]
        if band(float(low[2])) != "bottom":
            continue
        hookname = named(pt.name, HOOK_WORDS)
        out_list = out.bottom if hookname else out.left_out
        out_list.append(Point(tuple(float(x) for x in low), "bottom", pt.name,
                              f"an open round seat Ø{_mm(2 * s['r'])} (a plate hook's bowl)"
                              + (" and its name" if hookname else " – tick it if loads hang in it"),
                              sure=hookname, kind="hook", plate=s["plate"], axis=tuple(float(x) for x in s["d"])))
        found_in.add(s["part"])
    # parts without a mesh: the prototype's reading of the axes alone; named parts in which nothing was found
    for ip, pt in enumerate(parts):
        if not pt.has_mesh:
            _from_axes(pt, out, band)
        elif ip not in found_in and (named(pt.name, EYE_WORDS) or named(pt.name, HOOK_WORDS)):
            c = (pt.lo + pt.hi) / 2
            out.left_out.append(Point(tuple(float(x) for x in c), band(float(c[2])), pt.name,
                                      "named like a lift point but no level round hole or hook found: click its hole",
                                      sure=False, kind="named"))
    # a bow of a much thinner bar than the item's thickest bow is a handle
    thickest = max((bar for q, bar in bows if q.sure), default=0.0)
    for q, bar in bows:
        if q.sure and bar < BOW_THIN * thickest:
            q.sure = False
            q.why += " – not ticked: a much thinner bar than the item's bow (a handle?)"
    # a bow without a name is ticked only when no hole says where the item hangs
    if any(t.kind == "hole" and t.sure for t in out.top):
        for t in out.top:
            if t.kind == "bow" and t.sure and not named(t.part, EYE_WORDS):
                t.sure = False
                t.why += " – not ticked: a hole at the top is"
    pick_top(out.top, cog)
    for lst in (out.top, out.bottom, out.left_out):
        lst.sort(key=lambda q: (round(q.p[0], 4), round(q.p[1], 4), round(q.p[2], 4)))
    name_points(out.top, out.bottom, out.left_out)
    out.positions = propose_positions(out.bottom, out.top, cog)
    if Q is not None:
        for lst in (out.top, out.bottom, out.left_out):
            for q in lst:
                q.p = tuple(float(x) for x in Q.T @ np.array(q.p))
                if q.axis is not None:
                    q.axis = tuple(float(x) for x in Q.T @ np.array(q.axis))
        c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ Q
        out.lo, out.hi = c.min(axis=0), c.max(axis=0)
    return out


def _up_turn(up) -> np.ndarray | None:
    """The turn that brings ``up`` to +z; None when up is +z already (or not given)."""
    if up is None:
        return None
    try:
        u = np.asarray(up, float).reshape(-1)
    except (TypeError, ValueError):
        u = np.zeros(0)
    if u.shape != (3,) or not np.isfinite(u).all() or float(np.linalg.norm(u)) < 1e-9:
        raise OwnError("Up must be a direction: (0, 0, 1) for a model drawn Z up, (0, 1, 0) for Y up.")
    u = u / np.linalg.norm(u)
    return None if np.allclose(u, (0.0, 0.0, 1.0), atol=1e-9) else _turn_to_z(u)


def _turn_to_z(up) -> np.ndarray:
    """The turn that brings ``up`` to +z (a proper rotation)."""
    u = np.asarray(up, float)
    u = u / np.linalg.norm(u)
    z = np.array([0.0, 0.0, 1.0])
    v = np.cross(u, z)
    s, c = float(np.linalg.norm(v)), float(u @ z)
    if s < 1e-12:
        return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    k = v / s
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * (K @ K)


def _from_axes(pt: Part, out: Proposal, band) -> None:
    """A part without a mesh: holes and named hooks from the importer's axes alone (study 0505's prototype). The
    radius read this way is the largest on that line, so no bore is given."""
    hook, eye = named(pt.name, HOOK_WORDS), named(pt.name, EYE_WORDS)
    if not pt.boxed:                                        # where the part lies is not known: nothing is ticked
        if hook or eye:
            c = pt.M[:3, 3]
            out.left_out.append(Point(tuple(float(x) for x in c), "", pt.name,
                                      "named like a lift point, but the part has no mesh and no size: click its "
                                      "hole or bowl", sure=False, kind="named"))
        return
    level = []
    for row in pt.axes:
        dw = pt.M[:3, :3] @ row[3:6]
        n = float(np.linalg.norm(dw))
        if n < 1e-12:
            continue
        dw = dw / n
        if abs(dw[2]) > math.sin(LEVEL):
            continue
        level.append(((pt.M @ np.r_[row[0:3], 1.0])[:3], dw, float(row[6])))
    c = (pt.lo + pt.hi) / 2
    if hook and level:
        ow, dw, r = min(level, key=lambda a: a[0][2])
        cz = float(pt.lo[2])
        inner = float(cz + 2 * (ow[2] - r - cz)) if r else float(ow[2])
        q = ow + dw * float((c - ow) @ dw)
        out.bottom.append(Point((float(q[0]), float(q[1]), inner), "bottom", pt.name,
                                "a hook (its name, its bowl's round face)", kind="hook",
                                axis=tuple(float(x) for x in dw)))
        return
    holes = [a for a in level if HOLE_MIN <= a[2] <= HOLE_MAX]
    for ow, dw, r in holes:
        p = ow + dw * float((c - ow) @ dw)
        where = band(float(p[2]))
        P = Point(tuple(float(x) for x in p), where, pt.name,
                  "a round face with a level axis" + (" and its name" if eye else "")
                  + " – read from its axis only: check it is a hole", sure=bool(where) and eye, kind="hole",
                  axis=tuple(float(x) for x in dw))
        if where and P.sure:
            (out.top if where == "top" else out.bottom).append(P)
        else:
            out.left_out.append(P)
    if (eye or hook) and not holes:
        out.left_out.append(Point(tuple(float(x) for x in c), band(float(c[2])), pt.name,
                                  "named like a lift point but no level round hole or hook found: click its hole",
                                  sure=False, kind="named"))


def pick_top(top: list, cog) -> None:
    """Several close top holes in one plate (a yoke's) are alternatives: the one most nearly over the centre of
    gravity stays ticked, the others become spares. Two holes equally far from it stay both (used together)."""
    rows: dict = {}
    for t in top:
        if t.kind == "hole" and t.row >= 0 and t.sure and t.bore:
            rows.setdefault(t.row, []).append(t)
    for ts in rows.values():
        if len(ts) < 2:
            continue
        ts.sort(key=lambda t: (t.p[0], t.p[1]))
        pitch = max(math.dist(a.p, b.p) for a, b in zip(ts, ts[1:]))
        if pitch > CLOSE_ROW * ts[0].bore:
            continue                                       # lugs far apart: legs go to each
        dist = [math.hypot(t.p[0] - cog[0], t.p[1] - cog[1]) for t in ts]
        order = sorted(range(len(ts)), key=lambda i: dist[i])
        if len(ts) == 2 and abs(dist[0] - dist[1]) <= 0.15 * pitch:
            continue
        best = ts[order[0]]
        for t in ts:
            if t is not best:
                t.sure, t.spare = False, True
                t.why += " – another hole of the same plate; the one over the centre of gravity is ticked"


def name_points(top: list, bottom: list, left_out: list = ()) -> None:
    """Names for the rows: a part's own name when it says something and holds one point, else "Top 1" … / "A" …"""
    count: dict = {}
    for q in list(top) + list(bottom):
        count[q.part] = count.get(q.part, 0) + 1
    for i, q in enumerate(top):
        own = count[q.part] == 1 and not is_default_name(q.part)
        q.name = q.part if own else (f"Top {i + 1}" if len(top) > 1 else "Top")
    for i, q in enumerate(bottom):
        own = count[q.part] == 1 and not is_default_name(q.part)
        q.name = q.part if own else (chr(ord("A") + i) if i < 26 else f"P{i + 1}")
    for q in left_out:
        q.name = q.name or q.part


def propose_positions(bottom: list, top: list, cog=None) -> list:
    """Four or more equal bottom holes in one level row are positions: the pairs equally far from the middle (of the
    ticked top points, else the row's own), widest first; a hole without a partner is a position of its own. The WLLs
    stay empty: each is typed from the plate."""
    rows: dict = {}
    for i, b in enumerate(bottom):
        if b.kind == "hole" and b.row >= 0 and b.sure and b.level:
            rows.setdefault(b.row, []).append(i)
    rows = {k: v for k, v in rows.items() if len(v) >= 4}
    if len(rows) != 1 or sum(1 for b in bottom if b.sure) != len(next(iter(rows.values()))):
        return []                                           # only when the row is all there is below
    ids = next(iter(rows.values()))
    P = np.array([bottom[i].p for i in ids])
    v = P[-1] - P[0]
    v[2] = 0.0
    v /= max(float(np.linalg.norm(v)), 1e-12)
    tt = [np.array(t.p) for t in top if t.sure]
    mid = np.mean(tt, axis=0) if tt else P.mean(axis=0)
    s = (P - mid) @ v
    order = list(np.argsort(s))
    span = float(s.max() - s.min())
    tol = max(0.02 * span, 0.01)
    out, left = [], order[:]
    while left:
        a = left.pop(0)
        partner = next((b for b in reversed(left) if abs(s[a] + s[b]) <= tol), None)
        if partner is None:
            out.append((0.0, Position(f"at {s[a]:+.3g} m", [ids[a]])))
            continue
        left.remove(partner)
        w = float(s[partner] - s[a])
        out.append((w, Position(f"{w:.3g} m", sorted([ids[a], ids[partner]]))))
    out.sort(key=lambda x: -x[0])
    return [p for _w, p in out]


def guess_kind(top: list, bottom: list, up=None) -> str:
    """The kind proposed from the points (the user can change it): a top plate with spare holes = a yoke; three or
    more load points spread in plan = a frame; two or more in a line = a spreader / lifting beam; else a tool."""
    if any(t.spare for t in top):
        return "YOKE"
    Q = _up_turn(up)
    b = np.array([p.p for p in bottom if p.sure], float).reshape(-1, 3)
    b = (b if Q is None else b @ Q.T)[:, :2]
    if len(b) >= 3:
        s = np.linalg.svd(b - b.mean(axis=0), compute_uv=False)
        if s[-1] > 0.1 * s[0]:
            return "FRAME"
    return "SPREADER" if len(b) >= 2 else "TOOL"


def guess_up(parts: list) -> tuple:
    """Which way is up – "Z" or "Y" (many CAD models are drawn Y up): the way that gives a top AND a bottom point.
    (axis, its proposal); Z when both or neither do."""
    pz = propose(parts)
    py = propose(parts, up=(0.0, 1.0, 0.0))

    def score(pr: Proposal) -> int:
        t, b = sum(1 for q in pr.top if q.sure), sum(1 for q in pr.bottom if q.sure)
        return t + b if t and b else 0

    return ("Y", py) if score(py) > score(pz) else ("Z", pz)


def picked(p, where: str, part: str = "", bore: float | None = None, plate: float | None = None, axis=None) -> Point:
    """A point the user clicked himself (the hover picker's hole: its middle, Ø and plate)."""
    if where not in ("top", "bottom"):
        raise OwnError("A point is a top point (where the item hangs) or a bottom point (where a load hangs).")
    return Point(tuple(float(x) for x in p), where, part, "picked by you", sure=True, kind="picked", bore=bore,
                 plate=plate, axis=None if axis is None else tuple(float(x) for x in axis))


# ---------------------------------------------------------------------------------------------------------------------
# Mass and centre of gravity from the model

SEAM = 0.005              # a mesh with fewer open edges than this share is closed but for a seam the mesher left


def _seam_only(points, triangles) -> bool:
    """A surface ``lifting_load.solid`` calls open, looked at again: closed but for a few sliver triangles at a seam
    (where a bent bar runs smoothly into a straight one) – its volume is right. An open tube or a missing side has
    whole rims of open edges and stays open."""
    P = np.asarray(points, float).reshape(-1, 3)
    T = np.asarray(triangles, np.int64).reshape(-1, 3)
    if len(P) < 4 or len(T) < 4:
        return False
    lo, hi = P.min(axis=0), P.max(axis=0)
    size = float(np.linalg.norm(hi - lo)) or 1.0
    vols = []
    for origin in (0.5 * (lo + hi), 0.5 * (lo + hi) + np.array([0.37, -0.61, 0.73]) * size):
        a, b, c = P[T[:, 0]] - origin, P[T[:, 1]] - origin, P[T[:, 2]] - origin
        vols.append(float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6.0)
    if abs(vols[0]) < 1e-18 or abs(vols[1] - vols[0]) > 1e-4 * abs(vols[0]):
        return False
    _u, ids = np.unique(np.round(P / (size * 1e-6)).astype(np.int64), axis=0, return_inverse=True)
    t = ids.reshape(-1)[T]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    e = e[e[:, 0] != e[:, 1]]
    e.sort(axis=1)
    _k, counts = np.unique(e, axis=0, return_counts=True)
    return bool(len(counts)) and int((counts % 2).sum()) <= SEAM * len(counts)


def mass_cog(parts: list, density: float | None = None) -> tuple:
    """(mass kg, centre of gravity world m, [names of parts that are not closed solids]) from the parts' meshes:
    volume x density by each part's material (steel 7,850 kg/m³ when it names none; ``density`` for all when given).
    A hollow section drawn solid counts too heavy – the plate's mass wins (``OwnItem.mass_plate``)."""
    items, opened = [], []
    seen: dict = {}
    for pt in parts:
        if not pt.has_mesh:
            opened.append(pt.name)
            continue
        key = _mesh_key(pt)
        if key not in seen:
            sol = LD.solid(pt.points, pt.triangles)
            seen[key] = (sol, sol.closed or _seam_only(pt.points, pt.triangles))
        sol, closed = seen[key]
        if not closed:
            opened.append(pt.name)
        det = abs(float(np.linalg.det(pt.M[:3, :3])))
        rho = density if density else LD.density_of(pt.material)
        items.append((sol.volume * det * rho, (pt.M @ np.r_[sol.centroid, 1.0])[:3]))
    if not items:
        lo, hi = _item_box(parts) if parts else (np.zeros(3), np.zeros(3))
        return 0.0, (lo + hi) / 2, opened
    m, c = LD.combine(items)
    return float(m), np.asarray(c, float), opened


def hang(top: list, cog, up=None) -> tuple:
    """(tilt in degrees, horizontal offset in m) of the empty item hanging from its ticked top point(s). One point:
    the centre of gravity comes under it – the tilt is how far the item turns; several: legs to a hook over the
    centre of gravity – no tilt, the offset from the middle of the points."""
    pts = [np.array(t.p, float) for t in top if t.sure]
    if not pts:
        return 0.0, 0.0
    c = np.array(cog, float)
    Q = _up_turn(up)
    if Q is not None:
        pts, c = [Q @ q for q in pts], Q @ c
    if len(pts) == 1:
        v = c - pts[0]
        off = math.hypot(v[0], v[1])
        return math.degrees(math.atan2(off, max(1e-9, -v[2]))), off
    m = np.mean(pts, axis=0)
    return 0.0, math.hypot(c[0] - m[0], c[1] - m[1])


# ---------------------------------------------------------------------------------------------------------------------
# The item

@dataclass
class OwnItem:
    """An own piece of lifting gear while it is made or edited. Points in world coordinates (m) of the model it was
    read from (an item read back from its file: its own frame). ``up``: which way is up in those coordinates (a model
    drawn Y up: (0, 1, 0)) – the checks and the file read heights along it, the file itself is always z up. WLLs and
    masses in t."""
    name: str = ""
    kind: str = "SPREADER"                       # a key of KINDS
    top: list = field(default_factory=list)
    bottom: list = field(default_factory=list)
    left_out: list = field(default_factory=list)
    wll: float | None = None                     # typed; never guessed
    positions: list = field(default_factory=list)
    position: int = 0                            # the position in use
    top_sling_angle_max: float | None = None     # degrees to the plumb; None = the plate states none
    mass_model: float | None = None              # t, from the model
    mass_plate: float | None = None              # t, typed from the plate: it wins
    cog: tuple = (0.0, 0.0, 0.0)
    lo: tuple = (0.0, 0.0, 0.0)
    hi: tuple = (0.0, 0.0, 0.0)
    open_parts: list = field(default_factory=list)
    made_from: str = ""
    revision: int = 1
    source: str = SOURCE
    up: tuple = (0.0, 0.0, 1.0)

    def upright(self, p) -> np.ndarray:
        """A point or direction of the item with z up."""
        Q = _up_turn(self.up)
        return np.asarray(p, float) if Q is None else Q @ np.asarray(p, float)

    def box_upright(self) -> tuple:
        """(lo, hi) of the item's box with z up."""
        Q = _up_turn(self.up)
        lo, hi = np.asarray(self.lo, float), np.asarray(self.hi, float)
        if Q is None:
            return lo, hi
        c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ Q.T
        return c.min(axis=0), c.max(axis=0)

    @property
    def mass(self) -> float | None:
        return self.mass_plate if self.mass_plate else self.mass_model

    @property
    def mass_from(self) -> str:
        return "plate" if self.mass_plate else "model"

    def ticked(self, where: str) -> list:
        return [q for q in (self.top if where == "top" else self.bottom) if q.sure]

    def position_points(self, i: int | None = None) -> list:
        """The bottom points in use: the position's (``i``, default the one in use), all ticked ones without
        positions."""
        if not self.positions:
            return self.ticked("bottom")
        i = self.position if i is None else i
        if not 0 <= i < len(self.positions):
            return []
        return [self.bottom[k] for k in self.positions[i].bottom if 0 <= k < len(self.bottom) and self.bottom[k].sure]

    def position_wll(self, i: int | None = None) -> float | None:
        """The WLL (t) that counts: the position's own, else the item's."""
        if self.positions:
            i = self.position if i is None else i
            if 0 <= i < len(self.positions) and self.positions[i].wll:
                return self.positions[i].wll
        return self.wll

    def lowest_wll(self) -> float | None:
        """The lowest WLL of all positions – the item's one WLL as an older app reads it."""
        if not self.positions:
            return self.wll
        ws = [self.position_wll(i) for i in range(len(self.positions))]
        return None if any(w is None for w in ws) else min(ws)

    def angle_limit(self, i: int | None = None) -> float | None:
        if self.positions:
            i = self.position if i is None else i
            if 0 <= i < len(self.positions) and self.positions[i].top_sling_angle_max:
                return self.positions[i].top_sling_angle_max
        return self.top_sling_angle_max


def make(parts: list, name: str = "", made_from: str = "", up=None, density: float | None = None) -> OwnItem:
    """Everything the window shows when a model is picked, in one call: mass and centre of gravity from the model,
    the points proposed, the kind and the positions. WLLs stay empty."""
    if not parts:
        raise OwnError("No parts: pick a STEP file or select the item's parts.")
    Q = _up_turn(up)
    m, cog, opened = mass_cog(parts, density)
    pr = propose(parts, cog, up=up)
    item = OwnItem(name=name, top=pr.top, bottom=pr.bottom, left_out=pr.left_out, positions=pr.positions,
                   mass_model=m / 1000.0 if m > 0 else None, cog=tuple(float(x) for x in cog),
                   lo=tuple(float(x) for x in pr.lo), hi=tuple(float(x) for x in pr.hi), open_parts=opened,
                   made_from=made_from)
    if Q is not None:
        item.up = tuple(float(x) for x in Q.T @ np.array([0.0, 0.0, 1.0]))
    item.kind = guess_kind(item.top, item.bottom, up=item.up)
    return item


def set_kind(item: OwnItem, kind: str) -> None:
    if kind not in KINDS:
        raise OwnError(f"Unknown kind '{kind}': " + ", ".join(v[2] for v in KINDS.values()) + ".")
    item.kind = kind


# ---------------------------------------------------------------------------------------------------------------------
# Checks, in plain words

def checks(item: OwnItem) -> list:
    """The item's checks while it is made: ``Check(level, words, id)``. "red" refuses Use once / Save, "amber" is
    said and allowed, "note" is grey."""
    out = []
    tt, bb_all = item.ticked("top"), item.ticked("bottom")
    pos = item.positions
    if not (item.name or "").strip():
        out.append(Check(RED, "Give it a name.", "no_name"))
    if not pos and not item.wll:
        out.append(Check(RED, "Type the WLL from the item's plate or certificate – the app never guesses it.",
                         "no_wll"))
    if item.wll is not None and not _positive(item.wll):
        out.append(Check(RED, "The WLL must be above 0.", "bad_wll"))
    for i, p in enumerate(pos):
        if not p.wll and not item.wll:
            out.append(Check(RED, f"Type the WLL of position '{p.name}' from the item's plate – each hole position "
                                  f"has its own, the app never guesses it.", "no_position_wll"))
        if p.wll is not None and not _positive(p.wll):
            out.append(Check(RED, f"Position '{p.name}': the WLL must be above 0.", "bad_wll"))
        if not item.position_points(i):
            out.append(Check(RED, f"Position '{p.name}' has no ticked bottom point: tick its holes or remove the "
                                  f"position.", "empty_position"))
    if pos and not 0 <= item.position < len(pos):
        out.append(Check(RED, "Pick the position in use.", "no_position"))
    if pos:
        used = {k for p in pos for k in p.bottom}
        for k, b in enumerate(item.bottom):
            if b.sure and k not in used:
                out.append(Check(AMBER, f"'{b.label}' is ticked but in no position: it is left out of the item – "
                                        f"add it to a position or untick it.", "not_in_position"))
    if not tt:
        out.append(Check(RED, "Pick where it hangs: at least one top point (click in its hole).", "no_top"))
    if not bb_all:
        out.append(Check(RED, "Pick where loads hang from it: at least one bottom point.", "no_bottom"))
    if tt and bb_all:
        zt = min(float(item.upright(t.p)[2]) for t in tt)
        for b in bb_all:
            if float(item.upright(b.p)[2]) >= zt:
                out.append(Check(RED, f"'{b.label}' is not below the top point: a load point must hang lower than "
                                      f"where the item hangs.", "bottom_above_top"))
    limits = [("", item.top_sling_angle_max)] + [(p.name, p.top_sling_angle_max) for p in pos]
    for nm, lim in limits:
        if lim is not None and not (_number(lim) and 0.0 < lim < 90.0):
            out.append(Check(RED, ("The top sling angle limit" + (f" of position '{nm}'" if nm else "")
                                   + " must lie between 0° and 90° from the plumb (a plate that gives it from the "
                                     "level: 90° minus that)."), "bad_angle"))
    if tt:
        tilt, off = hang(tt, item.cog, item.up)
        if len(tt) == 1 and tilt > TILT_SAYS:
            out.append(Check(AMBER, f"Empty, it hangs {ut.deg(tilt, 1)} tilted: its centre of gravity is "
                                    f"{ut.mm(off, 0)} beside the top point. With the load it may hang level – "
                                    f"the plan checks that.", "tilt"))
        if len(tt) > 1 and off > OFF_SAYS:
            out.append(Check(AMBER, f"Its centre of gravity is {ut.mm(off, 0)} off the middle of its top "
                                    f"points: the legs to them will not share equally.", "cog_off"))
    for i in (range(len(pos)) if pos else [None]):
        w, bb = item.position_wll(i), item.position_points(i)
        if not w or not bb:
            continue
        share = w / len(bb)
        at = f" in position '{pos[i].name}'" if i is not None else ""
        for b in bb:
            if b.wll is not None and b.wll < share - 1e-9:
                out.append(Check(AMBER, f"'{b.label}': its own WLL {tonnes(b.wll)} is below its share of the "
                                        f"item's {tonnes(w)}{at} ({tonnes(share)}) – the plan limits the load to "
                                        f"{tonnes(b.wll * len(bb))} when it hangs evenly.", "point_wll"))
    for q in item.top + item.bottom:
        if (q.sure or q.spare) and q.wll is not None and not _positive(q.wll):
            out.append(Check(RED, f"'{q.label}': its own WLL must be above 0.", "bad_wll"))
    low = item.lowest_wll()
    if _positive(item.mass) and _positive(low) and item.mass > 0.5 * low:
        out.append(Check(AMBER, f"Its own mass {ut.t(item.mass, 2)} is more than half its WLL – check the WLL "
                                f"includes it or not (the plate says).", "mass_half"))
    if item.mass_plate is not None and not _positive(item.mass_plate):
        out.append(Check(RED, "The plate's mass must be above 0 (leave it empty to use the model's).",
                         "bad_mass"))
    if not item.mass:
        out.append(Check(RED, "Its own mass is not known: the model gives none – type the mass from the plate.",
                         "no_mass"))
    elif not _positive(item.mass):
        if item.mass_plate is None:
            out.append(Check(RED, "Its own mass from the model is not a number: type the mass from the plate.",
                             "bad_mass"))
    elif item.mass_plate:
        if not _positive(item.mass_model):
            out.append(Check(NOTE, f"Own mass {tonnes(item.mass_plate)} as typed from the plate.", "mass_plate"))
        else:
            far = abs(item.mass_model - item.mass_plate) > 0.25 * item.mass_plate
            out.append(Check(NOTE, f"The plate's {tonnes(item.mass_plate)} is used; the model gives "
                                   f"{tonnes(item.mass_model)}"
                                   + (" (a hollow section drawn solid counts too heavy)." if far else "."),
                             "mass_plate"))
    else:
        if item.open_parts:
            out.append(Check(AMBER, f"{len(item.open_parts)} part{'s are' if len(item.open_parts) != 1 else ' is'} "
                                    f"not a closed solid ('{item.open_parts[0]}'): the mass from the model is not "
                                    f"sure – type the mass from the plate.", "open_parts"))
        out.append(Check(NOTE, f"Own mass {tonnes(item.mass)} from the model (steel 7,850 kg/m³ where a part names "
                               f"no material). A hollow section drawn solid counts too heavy: type the plate's "
                               f"mass when it gives one.", "mass_model"))
    if len(tt) > 1 and item.top_sling_angle_max is None and not any(p.top_sling_angle_max for p in pos):
        out.append(Check(NOTE, "No top sling angle limit typed: the plan will not check how flat the top slings "
                               "stand. Type it when the plate or the instructions give one.", "no_angle"))
    return out


def use_checks(item: OwnItem, position: int | None = None, top_angles=None, load: float | None = None,
               shares=None) -> list:
    """The item's checks in a plan: the position in use decides the WLL; top slings flatter than the limit are red;
    a bottom point with its own WLL carries no more than that. ``top_angles``: each top sling's angle to the plumb
    (degrees; a list or an array – what is not a number is left out); ``load``: what hangs from the item (t);
    ``shares``: what each bottom point in use carries (t, in their order) – left out, the load hangs evenly."""
    out = []
    i = item.position if position is None else position
    if item.positions and not 0 <= i < len(item.positions):
        return [Check(RED, f"'{item.name}' has no position {i + 1}: pick one of its {len(item.positions)}.",
                      "no_position")]
    at = f" in position '{item.positions[i].name}'" if item.positions else ""
    w = item.position_wll(i)
    if not w:
        out.append(Check(RED, f"'{item.name}' has no WLL{at}: type it from the item's plate.", "no_wll"))
    elif load is not None and load > w * (1 + 1e-9):
        out.append(Check(RED, f"{tonnes(load)} hangs from '{item.name}': over its WLL{at} ({tonnes(w)}).",
                         "over_wll"))
    bb = item.position_points(i)
    try:
        part = None if shares is None else [float(x) for x in np.asarray(shares, float).ravel()]
    except (TypeError, ValueError):
        part = None
    if part is None and _positive(load) and bb:
        part = [load / len(bb)] * len(bb)
    for b, x in zip(bb, part or []):
        if _positive(b.wll) and math.isfinite(x) and x > b.wll * (1 + 1e-9):
            out.append(Check(RED, f"{tonnes(x)} hangs from '{b.label}' of '{item.name}': over that point's own WLL "
                                  f"({tonnes(b.wll)}).", "over_point_wll"))
    lim = item.angle_limit(i)
    try:
        angles = [float(a) for a in np.asarray([] if top_angles is None else top_angles, float).ravel()]
    except (TypeError, ValueError):
        angles = []
    angles = [a for a in angles if math.isfinite(a)]
    if _number(lim) and angles and max(angles) > lim + 0.05:
        worst = ut.deg(max(angles), 0)
        if worst == ut.angle(lim):                          # 45.4° against 45°: say what tells them apart
            worst = ut.deg(max(angles), 1)
        out.append(Check(RED, f"The top slings stand {worst} from the plumb: '{item.name}' allows at "
                              f"most {angle_words(lim)}{at}. Use longer top slings.", "sling_angle"))
    return out


def shackle_fit(bore: float | None, plate: float | None, pin: float, jaw: float | None = None,
                where: str = "") -> list:
    """Does a shackle go in a point's hole? ``bore`` / ``plate``: the hole's Ø and the plate's thickness (m; None =
    not known: nothing is checked), ``pin``: the shackle pin's Ø, ``jaw``: its inside width (m)."""
    out = []
    at = f" of '{where}'" if where else ""
    if bore and pin >= bore - 1e-9:
        a, b = _mm_apart(pin, bore)
        out.append(Check(RED, f"The Ø{a} shackle pin does not fit the Ø{b} hole{at}.", "pin_fit"))
    if plate and jaw and jaw <= plate + 1e-9:
        a, b = _mm_apart(jaw, plate)
        out.append(Check(RED, f"The shackle's {a} opening does not go over the {b} plate{at}.", "jaw_fit"))
    return out


def _mm_apart(a: float, b: float) -> tuple:
    """Two lengths (m) as size texts with as many decimals as tell them apart (64.4 against 64: "64.4 mm",
    "64.0 mm"; in the user's Sizes unit)."""
    ta = tb = ""
    for n in (0, 1, 2):
        ta, tb = ut.mm(a, n), ut.mm(b, n)
        if ta != tb or a == b:
            break
    return ta, tb


def node_summary(item: OwnItem) -> dict:
    """What the node maker shows for the item: its title, ins (the ticked top points), outs (the bottom points in
    use), WLL, mass and its positions."""
    w = item.position_wll()
    return {"title": f"{item.name} – {tonnes(w)}" if w else item.name, "kind": KINDS[item.kind][2],
            "ins": [t.label for t in item.ticked("top")], "outs": [b.label for b in item.position_points()],
            "wll": w, "mass": item.mass, "mass_from": item.mass_from,
            "positions": [(p.name, item.position_wll(i)) for i, p in enumerate(item.positions)]}


# ---------------------------------------------------------------------------------------------------------------------
# The item as a library file (format 1.1) and back

def origin(item: OwnItem) -> np.ndarray:
    """The item's own frame in the model's coordinates: under the middle of its ticked top points, halfway up
    (the frame itself stands z up: ``merged_mesh(parts, origin(item), item.up)``)."""
    tt = item.ticked("top")
    lo, hi = item.box_upright()
    xy = np.mean([item.upright(t.p)[:2] for t in tt], axis=0) if tt else (lo[:2] + hi[:2]) / 2
    o = np.array([xy[0], xy[1], (lo[2] + hi[2]) / 2])
    Q = _up_turn(item.up)
    return o if Q is None else Q.T @ o


def _r(v, n=4) -> list:
    return [round(float(x), n) + 0.0 for x in v]


def _opt(values: list, n=1):
    """A parallel list of optional numbers, None when none is known."""
    return [None if v is None else round(float(v), n) for v in values] if any(v is not None for v in values) else None


def item_data(item: OwnItem, refuse: bool = True) -> dict:
    """The item as a library file's data (format 1.1, ``lifting_library.write_item`` writes it). Only additions to
    1.0: an older app reads ``wll`` (the lowest of the positions), ``top`` (the points in use), ``bottom`` (the
    position in use), ``height`` and ``cog``. Refused (OwnError, the red checks' words) unless ``refuse`` is off."""
    from . import lifting_library as LL
    red = [c.words for c in checks(item) if c.level == RED]
    if red and refuse:
        raise OwnError(" ".join(red))
    o = origin(item)

    def loc(q):
        return _r(item.upright(np.array(q.p, float) - o))

    blo, bhi = item.box_upright()

    lib_kind, tool, _words = KINDS[item.kind]
    top, spare = item.ticked("top"), [t for t in item.top if t.spare and not t.sure]
    bottom = item.position_points()
    rig = {"top": [loc(t) for t in top], "bottom": [loc(b) for b in bottom],
           "height": round(float(bhi[2] - blo[2]), 3), "cog": _r(item.upright(np.array(item.cog, float) - o))}
    if tool:
        rig["tool"] = tool
    if spare:
        rig["top_spare"] = [loc(t) for t in spare]

    def extras(prefix: str, pts: list, into: dict) -> None:
        for key, vals, n in (("wll", [q.wll for q in pts], 4), ("bore", [None if q.bore is None else 1000 * q.bore
                                                                        for q in pts], 1),
                             ("plate", [None if q.plate is None else 1000 * q.plate for q in pts], 1)):
            got = _opt(vals, n)
            if got is not None:
                into[f"{prefix}_{key}"] = got

    extras("top", top, rig)
    extras("bottom", bottom, rig)
    if spare:
        extras("top_spare", spare, rig)
    names = [q.label for q in top] + [q.label for q in bottom]
    if any(names):
        rig["top_names"], rig["bottom_names"] = [q.label for q in top], [q.label for q in bottom]
    if item.positions:
        rows = []
        for i, p in enumerate(item.positions):
            pts = item.position_points(i)
            row = {"name": p.name, "bottom": [loc(b) for b in pts]}
            w_here = item.position_wll(i)                   # its own, else the item's: each row says what counts
            if _positive(w_here):
                row["wll"] = round(float(w_here), 4)
            if p.top_sling_angle_max:
                row["top_sling_angle_max"] = round(float(p.top_sling_angle_max), 2)
            extras("bottom", pts, row)
            row["bottom_names"] = [q.label for q in pts]
            rows.append(row)
        rig["positions"] = rows
        rig["position"] = int(item.position)
    if item.top_sling_angle_max:
        rig["top_sling_angle_max"] = round(float(item.top_sling_angle_max), 2)
    d = LL.new_item(lib_kind, item.name[:24], item.name, "t", "m", rigging=rig, source=item.source)
    d.pop("charts", None)
    low = item.lowest_wll()
    if _positive(low):
        d["wll"] = round(float(low), 4)
    if _positive(item.mass):
        d["mass"] = round(float(item.mass), 4)
    d["cog"] = rig["cog"]
    d["mass_from"] = item.mass_from
    d["revision"] = int(item.revision)
    if item.made_from:
        d["made_from"] = item.made_from
    d["format_version"] = LL.version_for(d)
    if refuse:                                              # never hand out what the library would refuse
        wrong = LL.from_data(d).problems
        if wrong:
            raise OwnError(" ".join(wrong))
    return d


def _points(vecs, where: str, names=None, wll=None, bore=None, plate=None, spare: bool = False,
            mass: float = 1.0) -> list:
    """Points of a file. ``mass``: the file's mass unit in t (a point's own WLL is in that unit)."""
    if vecs is None:
        return []
    what = "spare top" if spare else where
    if not isinstance(vecs, (list, tuple)) or not all(
            isinstance(v, (list, tuple)) and len(v) == 3 and all(_number(x) for x in v) for v in vecs):
        raise OwnError(f"The item's {what} points must be a list of [x, y, z] in metres.")
    out = []
    for i, v in enumerate(vecs):
        def at(lst, scale=1.0):
            x = lst[i] if isinstance(lst, list) and i < len(lst) else None
            return float(x) * scale if _number(x) else None
        nm = names[i] if isinstance(names, list) and i < len(names) and isinstance(names[i], str) else ""
        out.append(Point(tuple(float(x) for x in v), where, nm, "from the item's file", sure=not spare, kind="hole",
                         wll=at(wll, mass), bore=at(bore, 0.001), plate=at(plate, 0.001), spare=spare, name=nm))
    return out


def _whole(x, default: int) -> int:
    """A whole number of a file (not a truth value, not too large to count with), else ``default``."""
    return int(x) if isinstance(x, int) and not isinstance(x, bool) and abs(x) < 2 ** 31 else default


def read(item_or_data) -> OwnItem:
    """A library item (its ``Item`` or its file's data, 1.0 or 1.1) as an ``OwnItem`` in its own frame – for Edit…
    and for the checks in a plan. A 1.0 spreader reads as one position and no limit."""
    from . import lifting
    from . import lifting_library as LL
    item = item_or_data if isinstance(item_or_data, LL.Item) else LL.from_data(item_or_data)
    if item.problems:
        raise OwnError(item.problems[0])
    d = item.data
    kind = d.get("kind")
    r = d.get("rigging") if isinstance(d.get("rigging"), dict) else {}
    if kind not in ("spreader_beam", "lifting_frame", "lifting_tool"):
        raise OwnError(f"'{d.get('name', '')}' is not a spreader, a frame or a lifting tool (kind '{kind}').")
    fm = lifting.MASS_UNITS[LL.units_of(d)[0]] / 1000.0          # the file's mass unit → t
    key = {"spreader_beam": "SPREADER", "lifting_frame": "FRAME"}.get(kind) or \
        ("YOKE" if r.get("tool") == "yoke" else "TOOL")
    out = OwnItem(name=str(d.get("name", "")), kind=key, made_from=str(d.get("made_from", "")),
                  revision=_whole(d.get("revision"), 1), source=str(d.get("source", "")))
    out.top = _points(r.get("top"), "top", r.get("top_names"), r.get("top_wll"), r.get("top_bore"),
                      r.get("top_plate"), mass=fm)
    out.top += _points(r.get("top_spare"), "top", None, r.get("top_spare_wll"), r.get("top_spare_bore"),
                       r.get("top_spare_plate"), spare=True, mass=fm)
    w = d.get("wll")
    w = (w.get("straight", next(iter(w.values()), None)) if isinstance(w, dict) else w)
    w = float(w) * fm if _number(w) else None
    rows = r.get("positions") if isinstance(r.get("positions"), list) else []
    rows = [row for row in rows if isinstance(row, dict)]
    if rows:
        for row in rows:
            first = len(out.bottom)
            pts = _points(row.get("bottom"), "bottom", row.get("bottom_names"), row.get("bottom_wll"),
                          row.get("bottom_bore"), row.get("bottom_plate"), mass=fm)
            out.bottom += pts
            lim = row.get("top_sling_angle_max")
            out.positions.append(Position(str(row.get("name", "")), list(range(first, first + len(pts))),
                                          float(row["wll"]) * fm if _number(row.get("wll")) else None,
                                          float(lim) if _number(lim) else None))
        out.position = _whole(r.get("position"), 0)
        ws = [p.wll for p in out.positions]
        out.wll = None if all(x is not None for x in ws) else w
    else:
        out.bottom = _points(r.get("bottom"), "bottom", r.get("bottom_names"), r.get("bottom_wll"),
                             r.get("bottom_bore"), r.get("bottom_plate"), mass=fm)
        out.wll = w
    lim = r.get("top_sling_angle_max")
    out.top_sling_angle_max = float(lim) if _number(lim) else None
    m = d.get("mass")
    m = sum(x for x in m.values() if _number(x)) if isinstance(m, dict) else m
    mass = float(m) * fm if _number(m) else None
    if d.get("mass_from") == "plate":
        out.mass_plate = mass
    else:
        out.mass_model = mass
    cog = r.get("cog") or d.get("cog") or (0.0, 0.0, 0.0)
    ok = isinstance(cog, (list, tuple)) and len(cog) == 3 and all(_number(x) for x in cog)
    out.cog = tuple(float(x) for x in cog) if ok else (0.0, 0.0, 0.0)
    h = float(r.get("height", 0.0)) if _number(r.get("height")) else 0.0
    pts = np.array([q.p for q in out.top + out.bottom] or [(0.0, 0.0, 0.0)])
    out.lo = (float(pts[:, 0].min()), float(pts[:, 1].min()), -h / 2)
    out.hi = (float(pts[:, 0].max()), float(pts[:, 1].max()), h / 2)
    name_points([t for t in out.top if not t.name], [b for b in out.bottom if not b.name])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# "Use once": the copy a project keeps (plain data – the Blender side stores it, task 0606)

def project_ref(name: str) -> str:
    """How a load's spreader or a set node's ``ref`` names a copy kept in the project."""
    return PROJECT + str(name)


def is_project_ref(ref) -> bool:
    return isinstance(ref, str) and ref.startswith(PROJECT) and len(ref) > len(PROJECT)


def numbers_hash(data: dict) -> str:
    """A hash of the numbers that matter in a plan (WLLs, points, positions, limit, mass, centre of gravity): two
    items with the same hash check the same."""
    r = data.get("rigging") if isinstance(data.get("rigging"), dict) else {}
    keep = {k: r.get(k) for k in sorted(r) if k not in ("top_names", "bottom_names")}
    if isinstance(keep.get("positions"), list):             # a position's and its points' names are no numbers
        keep["positions"] = [{k: v for k, v in row.items() if k not in ("name", "bottom_names")}
                             if isinstance(row, dict) else row for row in keep["positions"]]
    text = json.dumps({"kind": data.get("kind"), "wll": data.get("wll"), "mass": data.get("mass"),
                       "units": data.get("units"), "rigging": keep}, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def project_copy(data: dict, library_path: str = "") -> dict:
    """What a project keeps of an item it uses – its whole file data, so the project opens on a PC without the
    library and never changes by itself. ``library_path``: where it was taken from ("" = made for this project
    only). The item's mesh is kept beside it by the Blender side (``merged_mesh``)."""
    from . import lifting_library as LL
    checked = LL.from_data(data)
    if checked.problems:
        raise OwnError("Not kept: " + " ".join(checked.problems))
    d = json.loads(json.dumps(checked.data))
    return {"format": COPY_FORMAT, "version": COPY_VERSION, "ref": project_ref(d.get("name", "")), "item": d,
            "hash": numbers_hash(d), "revision": _whole(d.get("revision"), 1),
            "from": str(library_path or "")}


def read_copy(copy) -> dict:
    """A project's copy checked (a dict or its JSON text): its item data. Refused in plain words."""
    from . import lifting_library as LL
    if isinstance(copy, (str, bytes)):
        try:
            copy = json.loads(copy)
        except RecursionError:
            raise OwnError("The project's copy of the lifting gear cannot be read (it is damaged).") from None
        except ValueError as e:
            raise OwnError(f"The project's copy of the lifting gear cannot be read ({e}).") from None
    if not isinstance(copy, dict) or copy.get("format") != COPY_FORMAT:
        raise OwnError("Not a project's copy of lifting gear.")
    v = copy.get("version")
    if not isinstance(v, int) or isinstance(v, bool) or v < 1:
        raise OwnError("The project's copy of the lifting gear has no version.")
    if v > COPY_VERSION:
        raise OwnError("Made with a newer Fresing Render – update the app to use this lifting gear.")
    item = LL.from_data(copy.get("item"))
    if item.problems:
        raise OwnError(item.problems[0])
    return item.data


def newer_in_library(copy: dict, library_data: dict | None) -> str | None:
    """The sentence for a project copy's card when the library holds a changed item of the same name – nothing
    changes until the user clicks; None when the copy is still what the library holds (or it holds none)."""
    if not isinstance(library_data, dict) or not isinstance(copy, dict):
        return None
    from . import lifting_library as LL
    if numbers_hash(library_data) == copy.get("hash"):
        return None
    if _whole(library_data.get("revision"), 1) < _whole(copy.get("revision"), 1):
        return None
    if LL.from_data(library_data).problems:                 # a damaged library item is never offered
        return None
    held = copy.get("item")
    name = str(held.get("name", "")) if isinstance(held, dict) else ""
    return f"A newer {name} is in your library – Use the new one"


def merged_mesh(parts: list, origin_world=None, up=None) -> dict:
    """The item's parts as ONE mesh in the item's own frame (float32 points, int32 triangles) – what "Use once"
    keeps in the project: ``points``, ``triangles``, ``part`` (the part of each triangle), ``names``. ``up``: the
    item's ``up`` when its model is not drawn z up – the mesh then stands z up, as the item's file does."""
    o = np.zeros(3) if origin_world is None else np.asarray(origin_world, float)
    Q = _up_turn(up)
    P, T, K, names = [], [], [], []
    n = 0
    for pt in parts:
        if not pt.has_mesh:
            continue
        w = pt.points.astype(float) @ pt.M[:3, :3].T + pt.M[:3, 3] - o
        if Q is not None:
            w = w @ Q.T
        tri = np.asarray(pt.triangles, np.int64)
        if float(np.linalg.det(pt.M[:3, :3])) < 0:
            tri = tri[:, ::-1]                              # a mirrored part: keep its faces facing out
        P.append(w.astype(np.float32))
        T.append((tri + n).astype(np.int32))
        K.append(np.full(len(tri), len(names), np.int32))
        names.append(pt.name)
        n += len(w)
    if not P:
        return {"points": np.zeros((0, 3), np.float32), "triangles": np.zeros((0, 3), np.int32),
                "part": np.zeros(0, np.int32), "names": []}
    return {"points": np.concatenate(P), "triangles": np.concatenate(T), "part": np.concatenate(K), "names": names}
