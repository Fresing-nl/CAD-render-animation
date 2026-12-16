"""Find joints, part 1 (task 0751, study 0590): which faces of two parts touch – no Blender, NumPy only.

The input is a FLAT list of placed parts (``Part``: a unique ``Shape`` + its world matrix), the way every import
already stores them: the mesh in the part's own coordinates (metres), its CAD faces (``fr_face_starts``) and its round
faces' axes (``fr_axes``, ``fr_axis_faces``, ``fr_axis_radii`` – task 0608: each round face's OWN radius). The STEP
tree is never read: a customer's file is often a flat list.

``contacts(parts)`` gives every ``Contact`` between parts whose boxes come within ``NEAR``:

* **flat** – two flat faces facing each other, ``-TOUCH … GAP`` apart and overlapping (a block on a plate, a guide
  block's side in its channel);
* **round** – a shaft in a bore on one axis, the bore up to ``ROUND_GAP`` of the shaft's radius larger (a pin in its
  eye, a rod in its barrel);
* **line** – a roller on a flat: a round shaft face whose axis lies parallel to a flat face of the other part, one
  radius away (study 0590 missed the scissor lift's two rollers).

Lengths inside the module are millimetres; everything handed out (``Contact``) is in metres and world coordinates,
like the input. ``Part.shape`` is shared by the copies of one part: its faces are read once (``faces_of``).

The joints themselves (what a contact lets move, rigid bodies, proposals) are ``core/auto_joints.py``.
The interface for the tasks after this one: ``tasks/0751/AUTO-JOINTS-API.md``.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field

import numpy as np

# tolerances, millimetres (study 0590's, kept where the scores held)
TOUCH = 0.05          # touching
GAP = 2.0             # a clearance still counts for what can move (guide blocks, pins in eyes)
NEAR = 10.0           # boxes this close are looked at
PAR = 0.9995          # cos of ~1.8°: parallel
PERP = 0.03           # |cos| below this: square
AXIS_OFF = 0.6        # two round faces on one axis
ROUND_GAP = 0.15      # a bore up to 15 % larger than its shaft (at most ROUND_GAP_MAX)
ROUND_GAP_MAX = 10.0
MIN_AREA = 1.0        # mm²: a flat overlap smaller than this is an edge, not a face
MIN_LENGTH = 0.5      # mm: round faces must overlap this much along their axis
FLAT = 0.9998         # every triangle of a flat face within ~1.1° of its normal


# ------------------------------------------------------------------------------------------------ the input

@dataclass(eq=False)
class Shape:
    """One unique mesh in its part's own coordinates, metres – what an import stores on a Blender mesh.

    ``points`` (n, 3); ``tris`` (t, 3) vertex indices, wound outwards (Blender's polygons of an imported part, one
    triangle each, in the import's order); ``face_starts`` the first triangle of every CAD face plus the count at the end
    (``fr_face_starts``; None: the whole mesh is one face); ``axes`` (k, 7) = point (3), direction (3), radius
    (``fr_axes`` as rows); ``axis_faces`` (m, 3) = first triangle, triangle count, axis row (``fr_axis_faces`` as rows);
    ``axis_radii`` (m,) each round face's own radius (``fr_axis_radii``; None: the axis's radius is used)."""
    points: np.ndarray
    tris: np.ndarray
    face_starts: np.ndarray | None = None
    axes: np.ndarray | None = None
    axis_faces: np.ndarray | None = None
    axis_radii: np.ndarray | None = None
    _faces: "Faces | None" = field(default=None, repr=False)


@dataclass(eq=False)
class Part:
    """A placed part. ``key``: a stable, unique id (the object's ``fr_uid`` or name) – proposals name parts by their
    index in the list given, and the order of the list never changes an answer (parts are sorted by ``key`` inside).
    ``name``: the part's name (the fastener rules read it). ``matrix`` (4, 4): world, metres (``matrix_world``)."""
    key: str
    name: str
    shape: Shape
    matrix: np.ndarray


# ------------------------------------------------------------------------------------------------ the output

@dataclass
class Contact:
    """A contact between parts ``a`` and ``b`` (indices into the part list), world coordinates, metres.

    ``kind``: "flat" | "round" | "line". ``touching``: within ``TOUCH`` (else a clearance up to ``GAP``).
    ``direction``: flat – ``a``'s outward normal (towards ``b``); round / line – the axis (of the shaft / roller).
    ``point``: flat – the middle of the overlap; round – the middle of the overlap on the axis; line – the middle of
    the line where the roller meets the flat. ``area``: m² (round: the overlap's length x the shaft's circumference;
    line: the line's length x 1 mm). ``radius``: round – the shaft's own radius; line – the roller's. ``hole_radius``:
    round – the bore's own radius. ``shaft``: round / line – the part that holds the shaft / roller (``a`` or ``b``).
    ``length``: round / line – the overlap along the axis. ``gap``: the clearance (bore minus shaft, or between the
    faces), m."""
    a: int
    b: int
    kind: str
    touching: bool
    direction: np.ndarray
    point: np.ndarray
    area: float
    gap: float = 0.0
    radius: float = 0.0
    hole_radius: float = 0.0
    shaft: int = -1
    length: float = 0.0


# ------------------------------------------------------------------------------------------------ faces of a shape

@dataclass
class Faces:
    """A shape's faces in its own coordinates, millimetres (made once per shape, ``faces_of``)."""
    pos: np.ndarray            # (n, 3) mm
    tri: np.ndarray            # (t, 3)
    pn: np.ndarray             # (k, 3) flat faces: unit normals, out of the material
    parea: np.ndarray          # (k,) mm²
    plo: np.ndarray            # (k,) first triangle
    phi: np.ndarray            # (k,) one past the last
    ro: np.ndarray             # (m, 3) round faces: a point on the axis
    rd: np.ndarray             # (m, 3) unit direction
    rr: np.ndarray             # (m,) own radius, mm
    rs: np.ndarray             # (m,) +1 shaft (material inside), -1 bore (material outside)
    rt0: np.ndarray            # (m,) extent along rd from ro
    rt1: np.ndarray
    rarea: np.ndarray          # (m,) mm²
    lo: np.ndarray             # (3,) box
    hi: np.ndarray
    volume: float              # mm³


def from_blender_like(points, tris, face_starts=None, axes=None, axis_faces=None, axis_radii=None) -> Shape:
    """A ``Shape`` from flat lists as a Blender mesh keeps them (``fr_axes`` 7 numbers a row, ``fr_axis_faces`` 3)."""
    ax = None if axes is None else np.asarray(axes, np.float64).ravel()
    af = None if axis_faces is None else np.asarray(axis_faces, np.int64).ravel()
    return Shape(np.asarray(points, np.float64).reshape(-1, 3), np.asarray(tris, np.int64).reshape(-1, 3),
                 None if face_starts is None else np.asarray(face_starts, np.int64).ravel(),
                 None if ax is None else ax[:len(ax) // 7 * 7].reshape(-1, 7),
                 None if af is None else af[:len(af) // 3 * 3].reshape(-1, 3),
                 None if axis_radii is None else np.asarray(axis_radii, np.float64).ravel())


def faces_of(shape: Shape) -> Faces:
    """The shape's flat and round faces (cached on the shape)."""
    if shape._faces is None:
        shape._faces = _read_faces(shape)
    return shape._faces


def _read_faces(shape: Shape) -> Faces:
    raise NotImplementedError


# ------------------------------------------------------------------------------------------------ contacts

def contacts(parts: list[Part], chosen=None) -> list[Contact]:
    """Every contact between the parts (``chosen``: indices – only pairs with at least one of them)."""
    raise NotImplementedError


# ------------------------------------------------------------------------------------------------ an import's cache

def from_cache(folder: str) -> list[Part]:
    """The placed parts of an import's cache (``tree.json`` + ``meshes.npz``) as a flat list (tests, tools).
    ``Part.key`` = the node's ``uid`` (its path of names, as ``fr_uid``)."""
    with open(os.path.join(folder, "tree.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    arr = np.load(os.path.join(folder, "meshes.npz"))
    shapes: list = []
    for mid, meta in enumerate(info["meshes"]):
        if f"p{mid}" not in arr:
            shapes.append(None)
            continue
        shapes.append(from_blender_like(arr[f"p{mid}"], arr[f"t{mid}"], arr[f"f{mid}"] if f"f{mid}" in arr else None,
                                        [v for a in meta.get("axes") or [] for v in a], meta.get("axis_faces") or [],
                                        meta.get("axis_radii") or None))
    world: list = [None] * len(info["nodes"])
    out = []
    for i, n in enumerate(info["nodes"]):
        L = np.array(n["matrix"], np.float64) if n.get("matrix") is not None else np.eye(4)
        world[i] = L if n["parent"] < 0 else world[n["parent"]] @ L
        if n["kind"] == "part" and n.get("mesh", -1) >= 0 and shapes[n["mesh"]] is not None:
            out.append(Part(n["uid"], n["name"], shapes[n["mesh"]], world[i]))
    return out
