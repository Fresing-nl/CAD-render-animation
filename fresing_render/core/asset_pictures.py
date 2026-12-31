"""The pictures of Fresing's own environments and props in the Assets window and the panel strips (task 0508, the
owner's OK round: "real small pictures instead of icons, made and cached like 0544's gear pictures"). No Blender –
tested.

A picture is a small flat-shaded drawing of the app's own model (``core/surroundings`` / ``core/props_detail``) drawn
the way the gear pictures are (``core/lifting_pictures``: the same shading, rim and PNG); what is drawn is decided
here, the meshes and the drawing on the graphics card in ``blender/asset_pictures.py``. Never in a project: a PNG
cache per PC (``<the app's cache folder>/asset_pictures/v<VERSION>/``).

* ``key(kind, code)`` – the picture's key: ``environment/FACTORY``, ``prop/PALLET``.
* ``colour(mat)`` – the flat colour of one of the code looks (sRGB-ish 0…1); an unknown key is a quiet grey.
* ``VIEW`` – (turn, look down) in degrees per kind; ``WINDOW`` – the part of a big layout that is drawn (m).
"""
from __future__ import annotations

import json

import numpy as np

VERSION = 1                  # raise when a picture's shapes, colours or view change: the cache makes them again
SIZE = 256                   # one size: the window's cells and the strip scale it down

KINDS = ("environment", "prop", "part")

# what one picture of a layout shows (``surroundings.build``): the roles drawn, the machine's stand-in
ENV_ROLES = ("floor", "structure", "contents", "shell", "rim", "back", "side", "brand")      # not "lights" (emitters), not "high" (trusses over it)
MACHINE = (3.0, 2.0, 2.5)    # the machine the layout is made round (m), drawn as a pale box in the middle
MACHINE_RGB = (0.70, 0.75, 0.82)
DETAIL = {"WAREHOUSE": "SIMPLE"}   # its ~10,000 detailed shelf boxes took 1 s to draw; the simple racks read the same

VIEW = {"environment": (-32.0, -34.0), "prop": (-30.0, -18.0), "part": (-35.0, -24.0)}   # a negative look down = from above (lifting_pictures._view)
WINDOW = {"DECK": (-18.0, 10.0, -11.0, 11.0, -3.5), "QUAY": (-20.0, 20.0, -16.0, 14.0, -4.0)}   # x0 x1 y0 y1 z0 (the shed behind left out)
WATER = {"DECK": (-18.0, 10.0, -14.0, 14.0, -3.0), "QUAY": (-20.0, 20.0, 8.0, 14.0, -3.0)}      # x0 x1 y0 y1 z


def water(code: str):
    """The sea beside a deck or a quay: (verts, tris), or None."""
    w = WATER.get(code)
    if w is None:
        return None
    x0, x1, y0, y1, z = w
    return (np.array([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], float), np.array([(0, 1, 2), (0, 2, 3)]))


_C = {
    # floors and buildings
    "floor_epoxy": (0.70, 0.71, 0.70), "floor_epoxy_green": (0.42, 0.52, 0.47), "floor_concrete": (0.62, 0.61, 0.58),
    "concrete": (0.60, 0.59, 0.56), "kerb": (0.70, 0.69, 0.66), "deck": (0.33, 0.38, 0.36), "line_yellow": (0.95, 0.78, 0.10),
    "wall_panel": (0.82, 0.83, 0.82), "wall_panel_out": (0.74, 0.75, 0.76), "wall_dado": (0.45, 0.47, 0.50),
    "roof": (0.70, 0.71, 0.72), "window": (0.42, 0.55, 0.64), "skylight": (0.62, 0.72, 0.80), "door": (0.55, 0.57, 0.60),
    "glass_dark": (0.18, 0.22, 0.26), "steel_column": (0.30, 0.42, 0.58), "primer": (0.55, 0.30, 0.22),
    "galvanized": (0.68, 0.70, 0.71), "rail_steel": (0.48, 0.49, 0.50), "rail_yellow": (0.95, 0.78, 0.10),
    "crane_yellow": (0.95, 0.72, 0.08), "bollard": (0.20, 0.20, 0.21), "rubber": (0.10, 0.10, 0.11),
    "light": (0.95, 0.95, 0.90), "lamp_head": (0.85, 0.86, 0.84), "light_housing": (0.55, 0.56, 0.57),
    # ships
    "hull": (0.15, 0.20, 0.30), "hull_red": (0.55, 0.12, 0.10), "deckhouse": (0.88, 0.88, 0.86),
    # contents
    "container_blue": (0.10, 0.25, 0.48), "container_red": (0.50, 0.12, 0.10), "container_green": (0.12, 0.32, 0.20),
    "container_white": (0.85, 0.85, 0.82), "container_grey": (0.52, 0.54, 0.55), "container_frame": (0.30, 0.31, 0.33),
    "prop_container_blue": (0.10, 0.25, 0.48), "machine_blue": (0.18, 0.36, 0.60), "machine_body": (0.80, 0.80, 0.77),
    "machine_dark": (0.22, 0.23, 0.25), "cabinet_grey": (0.62, 0.64, 0.66), "cabinet_red": (0.62, 0.12, 0.10),
    "bench_top": (0.55, 0.45, 0.32), "bin_blue": (0.15, 0.32, 0.62), "cardboard": (0.66, 0.52, 0.34),
    "wood": (0.70, 0.56, 0.38), "wood_2": (0.62, 0.49, 0.33), "wood_block": (0.58, 0.45, 0.30), "wrap": (0.80, 0.82, 0.84),
    "rack_blue": (0.12, 0.30, 0.58), "rack_orange": (0.90, 0.45, 0.10),
    # props
    "weld_curtain": (0.55, 0.20, 0.10), "steel_plate": (0.42, 0.44, 0.45), "steel_bar": (0.38, 0.39, 0.40),
    "asphalt": (0.24, 0.25, 0.25), "bottle_red": (0.62, 0.12, 0.10),
    "aluminium": (0.75, 0.76, 0.78), "barrier": (0.95, 0.78, 0.10), "barrier_foot": (0.18, 0.18, 0.19),
    "bottle_white": (0.85, 0.85, 0.82), "bottle_green": (0.10, 0.28, 0.14), "bottle_brass": (0.72, 0.58, 0.28),
    "bottle_label": (0.80, 0.80, 0.76),
    "barrier_frame": (0.20, 0.20, 0.21), "bottle_grey": (0.48, 0.50, 0.52), "brass": (0.72, 0.58, 0.28),
    "casting_hole": (0.15, 0.15, 0.15), "ibc_tank": (0.88, 0.88, 0.84), "ibc_cap": (0.15, 0.30, 0.60),
    "ibc_valve": (0.20, 0.20, 0.22), "plate_grey": (0.55, 0.57, 0.59), "tank_label": (0.92, 0.92, 0.90),
    "trolley_grey": (0.40, 0.42, 0.45), "trolley_red": (0.70, 0.12, 0.10), "warning_yellow": (0.95, 0.78, 0.10),
    "tape": (0.95, 0.78, 0.10), "reflective": (0.85, 0.86, 0.80), "shoulder_black": (0.10, 0.10, 0.11),
    "shoulder_green": (0.15, 0.45, 0.22), "shoulder_maroon": (0.45, 0.10, 0.12), "shoulder_white": (0.90, 0.90, 0.88),
    # the exhibition stand (task 0643): white, in a quiet blue – the real one has the brand kit's colours
    "st_floor.white": (0.84, 0.85, 0.86), "st_wall.white": (0.90, 0.905, 0.91), "st_frame.white": (0.80, 0.81, 0.82),
    "st_edge": (0.15, 0.32, 0.52), "st_band": (0.15, 0.32, 0.52), "st_box": (0.10, 0.22, 0.38), "st_led": (0.98, 0.97, 0.92),
    # the person
    "skin_1": (0.85, 0.66, 0.54), "lips": (0.65, 0.35, 0.33), "eye_dark": (0.12, 0.10, 0.10), "hair_dark": (0.20, 0.15, 0.12),
    "helmet_yellow": (0.96, 0.80, 0.12), "cloth_navy": (0.14, 0.20, 0.36), "cloth_navy_dark": (0.10, 0.14, 0.26),
    "boots_black": (0.10, 0.10, 0.10), "sole_rubber": (0.12, 0.12, 0.12),
}
GREY = (0.60, 0.61, 0.62)
SEA_RGB = (0.12, 0.32, 0.44)


def colour(mat: str) -> tuple:
    """The flat colour of a code look; a key the table does not know (a newer look) is a quiet grey."""
    return _C.get(mat, GREY)


def known(mat: str) -> bool:
    return mat in _C


def key(kind: str, code: str) -> str:
    """A part of the library (task 0859b): with its kind's version, so a kind that draws another shape gets a new picture."""
    if kind == "part":
        from . import parts
        if code.startswith("own:"):                                      # a kept part (task 0859i): its settings and looks are its key
            import hashlib
            k = parts.get(json.loads(code[4:])["kind"])
            return f"part/own-{hashlib.blake2b(code.encode(), digest_size=10).hexdigest()}.{k.version}"
        k = parts.kinds().get(code)
        return f"part/{code}.{k.version if k is not None else 0}"
    return f"{kind}/{code}"


# the parts library (task 0859b): the flat colour of a look without a RAL colour, by its material
METAL = {"galvanized": (0.68, 0.70, 0.71), "steel_machined": (0.62, 0.64, 0.66), "zinc_plated": (0.72, 0.73, 0.74),
         "rubber_black": (0.13, 0.13, 0.14)}


def part_look(look) -> tuple:
    """The flat colour of a ``core.parts.Look``."""
    from . import ral
    got = ral.parse_colour(look.colour) if look.colour else None
    return got[1] if got else METAL.get(look.material, GREY)


def part_of(code: str) -> tuple:
    """(kind, settings, {part key: (material, colour)}) of a part's code: a kind's id, or a kept part's ``own:{…}``."""
    from . import parts
    if not code.startswith("own:"):
        return parts.get(code), None, {}
    d = json.loads(code[4:])
    return parts.get(d["kind"]), d["s"], d["looks"]


def part_settings(kind, s=None) -> dict:
    """The settings a kind is drawn with: its start (or ``s``), a long thin one shortened so it is more than a line."""
    from .parts import shapes
    s = kind.settle(s or kind.start).s
    f = next((f for f in kind.fields if f.key == "length"), None)
    if f is None or f.lo is None:
        return s
    v = np.concatenate([shapes.mesh_of(p).v for ps in kind.parts(s).values() for _look, p in ps.values()])
    size = sorted(v.max(axis=0) - v.min(axis=0))
    return kind.with_(s, length=4 * size[1]).s if size[2] > 5 * size[1] and size[2] > 0.9 * s["length"] else s


def file_name(k: str) -> str:
    safe = "".join(c if c.isalnum() or c in "_-." else "_" for c in k.replace("/", "__"))
    return f"{safe}_{SIZE}.png"


def clamp(verts: np.ndarray, tris: np.ndarray, code: str) -> tuple:
    """A big layout is drawn only round the machine: points pulled into ``WINDOW`` (exact for the upright boxes it is
    made of – a deck 60 m long ends at the picture's edge), triangles wholly outside it dropped. Returns
    (points, triangles)."""
    w = WINDOW.get(code)
    tris = np.asarray(tris, np.int64)
    if w is None or not len(tris):
        return verts, tris
    x0, x1, y0, y1, z0 = w
    v = np.array(verts, float)
    P = v[tris]
    lo, hi = P.min(axis=1), P.max(axis=1)
    keep = (hi[:, 0] >= x0) & (lo[:, 0] <= x1) & (hi[:, 1] >= y0) & (lo[:, 1] <= y1) & (hi[:, 2] >= z0)
    v[:, 0] = np.clip(v[:, 0], x0, x1)
    v[:, 1] = np.clip(v[:, 1], y0, y1)
    v[:, 2] = np.maximum(v[:, 2], z0)
    return v, tris[keep]


def sea_grid(half: float = 14.0, n: int = 40) -> tuple:
    """The open sea's picture: a patch of waves (two crossing swells) – (verts, tris)."""
    xs = np.linspace(-half, half, n + 1)
    X, Y = np.meshgrid(xs, xs)
    Z = 0.35 * np.sin(X * 0.55 + Y * 0.20) + 0.18 * np.sin(Y * 0.9 - X * 0.3 + 1.0)
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
    i = np.arange(n)[:, None] * (n + 1) + np.arange(n)[None, :]
    a, b, c, d = i, i + 1, i + n + 2, i + n + 1
    T = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
    return V, T


def facing(verts: np.ndarray, tris: np.ndarray, view) -> np.ndarray:
    """Which triangles show their front (right-hand rule) to the eye of ``view``: a hall's walls and roof are drawn
    from inside only, so the near walls drop away, and the roof is never drawn – a cut-away seen from above."""
    from . import lifting_pictures as LP
    eye = LP._view(np.eye(3), view)[:, 2]               # the picture's "towards the eye" in the model's frame
    P = np.asarray(verts, float)[np.asarray(tris)]
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    upright = np.abs(nrm[:, 2]) < 0.7 * np.linalg.norm(nrm, axis=1)     # the roof goes whichever way it faces
    return (nrm @ eye > 0) & upright
