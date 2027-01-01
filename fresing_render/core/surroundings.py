"""Surroundings: where the machine stands. Pure Python (no Blender), so it can be tested alone.

A layout is a list of simple shapes in metres, in a frame centred on the machine with the floor
(deck, quay, hall floor) at z = 0. ``blender/surroundings.py`` turns the shapes into meshes and
puts the frame under the model. Everything is made in code: no photos, no downloads.

Nothing is placed inside the machine's own space (``keepout``): the machine's footprint plus a
clearance all round, from the floor up to its height plus a margin.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace

from . import floor_wear, open_ground, quay_place, ship_hull, ship_setup

# ---------------------------------------------------------------------------
# the choices (also the items of the Background setting; numbers are stored in project files)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Kind:
    id: str
    number: int          # stored in .blend files: never change or reuse
    label: str
    group: str           # studio | photo | offshore | workshop
    icon: str
    description: str


KINDS: tuple[Kind, ...] = (
    Kind("COLOR", 0, "Solid colour", "studio", "COLOR",
         "One flat colour behind the machine, with studio light. Pick the colour below"),
    Kind("TRANSPARENT", 3, "None (transparent)", "studio", "TEXTURE",
         "No background: a PNG you can put on any slide or web page. The machine keeps its light"),
    Kind("SKY", 2, "Sky", "studio", "LIGHT_SUN",
         "Open sky with a sun. Set the sun height and turn it below"),
    Kind("HDRI", 1, "360° photo", "photo", "IMAGE_BACKGROUND",
         "A 360° photo (HDRI) from your library is the background and the light. The machine stands "
         "on the photo's ground with its own shadow"),
    Kind("SEA", 4, "Open sea", "offshore", "MOD_OCEAN",
         "Sea to the horizon under a sky. The machine stands on the water line: lower or raise the water "
         "under 'Water level'"),
    Kind("DECK", 5, "Vessel deck", "offshore", "MOD_OCEAN",
         "The machine on the work deck of a vessel at sea: steel deck, railings, containers"),
    Kind("QUAY", 6, "Quayside", "offshore", "MOD_OCEAN",
         "The machine on a concrete quay with bollards, the water behind it"),
    Kind("FACTORY", 7, "Clean factory hall", "workshop", "HOME",
         "A bright, clean factory hall: epoxy floor with walkway lines, columns, roof trusses, light lines"),
    Kind("CNC", 8, "CNC machining hall", "workshop", "HOME",
         "A machining hall with rows of machine tools and racks along the walls"),
    Kind("ASSEMBLY", 9, "Assembly hall", "workshop", "HOME",
         "A tall assembly hall with an overhead crane, workbenches and frames being built"),
    Kind("WAREHOUSE", 10, "Warehouse", "workshop", "HOME",
         "A warehouse with pallet racks and pallets around the machine"),
    Kind("WORKSHOP_CRANE", 11, "Workshop with overhead crane", "workshop", "HOME",
         "A workshop made round the machine: an overhead crane that lifts and moves, welding bays, racks with steel and "
         "an open door to the yard. You can change it in the Surroundings maker"),
    Kind("SHOWROOM", 12, "Exhibition stand", "showroom", "HOME",
         "The machine on an exhibition stand in your company's colours: a raised floor, two walls with the logo, a light "
         "frame above and a soft light. Pick the style and the brand kit below"),
)
KIND = {k.id: k for k in KINDS}
# short names for the panel header (at most 12 characters: the panel title must stay readable)
SHORT = {"COLOR": "Solid colour", "TRANSPARENT": "Transparent", "SKY": "Sky", "HDRI": "360° photo",
         "SEA": "Open sea", "DECK": "Vessel deck", "QUAY": "Quayside", "FACTORY": "Factory",
         "CNC": "CNC hall", "ASSEMBLY": "Assembly", "WAREHOUSE": "Warehouse", "WORKSHOP_CRANE": "Crane hall",
         "SHOWROOM": "Stand"}
GROUP_LABELS = {"studio": "Studio", "photo": "Photo", "offshore": "Offshore", "workshop": "Workshop",
                "showroom": "Showroom"}

BUILT = tuple(k.id for k in KINDS if k.group in ("offshore", "workshop", "showroom"))   # made in 3D by the app
SEA_KINDS = ("SEA", "DECK", "QUAY")
HALL_KINDS = ("FACTORY", "CNC", "ASSEMBLY", "WAREHOUSE")
CRANE_HALL = "WORKSHOP_CRANE"      # task 0639a: a workshop of the Surroundings maker (core/bg_workshop.py)
INDOOR_KINDS = HALL_KINDS + (CRANE_HALL, "SHOWROOM")      # no weather falls there; all but the crane hall lit by the lights
SKY_LIT = SEA_KINDS + (CRANE_HALL,)   # the sky lights these (task 0639c: the crane hall's open door shows it)

SEA_RADIUS = 20000.0      # metres: the sea reaches (almost) the horizon
SEA_RIM = 400.0           # the outer edge of the sea rises this much: no gap under the horizon


def label(kind: str) -> str:
    """A built kind's name in object names ("Vessel deck"; the open ground has no background of its own)."""
    return KIND[kind].label if kind in KIND else {"GROUND": "Open ground"}[kind]


def enum_items() -> list:
    """Items for the Background setting, grouped under headings (Blender EnumProperty format)."""
    items: list = []
    group = None
    for k in KINDS:
        if k.group != group:
            if group is not None:
                items.append(None)
            items.append(("", GROUP_LABELS[k.group], ""))
            group = k.group
        items.append((k.id, k.label, k.description, k.icon, k.number))
    return items


# ---------------------------------------------------------------------------
# shapes
# ---------------------------------------------------------------------------


@dataclass
class Box:
    """Box standing on z (bottom face), centred on x/y, turned ``rot`` radians around z."""
    mat: str
    x: float
    y: float
    z: float
    sx: float
    sy: float
    sz: float
    rot: float = 0.0


@dataclass
class Beam:
    """Rectangular bar from p0 to p1; ``w`` sideways, ``h`` in the most upward direction."""
    mat: str
    p0: tuple
    p1: tuple
    w: float
    h: float


@dataclass
class Tube:
    mat: str
    p0: tuple
    p1: tuple
    r: float
    seg: int = 10


@dataclass
class Sphere:
    mat: str
    c: tuple
    r: float
    seg: int = 12


@dataclass
class Loft:
    """A skin through rings of points (task 0155: the detailed props and the person). Every ring has the same number
    of points; ``closed`` rings wrap round (a tube), open ones make a strip (a corrugated wall). ``caps`` closes the
    first and last closed ring with a fan to its centre. ``smooth`` shades it smooth."""
    mat: str
    rings: tuple
    closed: bool = True
    caps: bool = True
    smooth: bool = True


@dataclass
class Quad:
    """A flat panel; its front side (normal by the right-hand rule of p0→p1→p2) is the visible side."""
    mat: str
    pts: tuple


@dataclass
class Patch:
    """A mesh of its own (task 0638: the open ground, a quay's top): points and quads, facing up."""
    mat: str
    pts: object
    faces: object
    smooth: bool = True


def _rot(x: float, y: float, a: float) -> tuple[float, float]:
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def _move_pt(p, dx, dy, dz, a):
    x, y = _rot(p[0], p[1], a)
    return (x + dx, y + dy, p[2] + dz)


def place(shapes, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0, rot: float = 0.0) -> list:
    """Copies of ``shapes`` turned by ``rot`` around z and moved by (dx, dy, dz)."""
    out = []
    for s in shapes:
        if isinstance(s, Box):
            x, y = _rot(s.x, s.y, rot)
            out.append(replace(s, x=x + dx, y=y + dy, z=s.z + dz, rot=s.rot + rot))
        elif isinstance(s, (Beam, Tube)):
            out.append(replace(s, p0=_move_pt(s.p0, dx, dy, dz, rot), p1=_move_pt(s.p1, dx, dy, dz, rot)))
        elif isinstance(s, Sphere):
            out.append(replace(s, c=_move_pt(s.c, dx, dy, dz, rot)))
        elif isinstance(s, Quad):
            out.append(replace(s, pts=tuple(_move_pt(p, dx, dy, dz, rot) for p in s.pts)))
        elif isinstance(s, Loft):
            out.append(replace(s, rings=tuple(tuple(_move_pt(p, dx, dy, dz, rot) for p in r) for r in s.rings)))
    return out


def recolor(shapes, mapping: dict) -> list:
    return [replace(s, mat=mapping.get(s.mat, s.mat)) for s in shapes]


def quad_normal(q: Quad) -> tuple[float, float, float]:
    """Unit normal of a panel's front side (the side that is drawn)."""
    p0, p1, p2 = q.pts[0], q.pts[1], q.pts[2]
    a = [p1[i] - p0[i] for i in range(3)]
    b = [p2[i] - p1[i] for i in range(3)]
    n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    length = math.sqrt(sum(c * c for c in n)) or 1.0
    return tuple(c / length for c in n)


def footprint(shape) -> tuple[float, float, float, float, float, float]:
    """(xmin, xmax, ymin, ymax, zmin, zmax) of a shape (boxes: of their turned corners)."""
    if isinstance(shape, Box):
        pts = []
        for cx in (-shape.sx / 2, shape.sx / 2):
            for cy in (-shape.sy / 2, shape.sy / 2):
                x, y = _rot(cx, cy, shape.rot)
                pts.append((x + shape.x, y + shape.y))
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), max(xs), min(ys), max(ys), shape.z, shape.z + shape.sz
    if isinstance(shape, (Beam, Tube)):
        pad = shape.r if isinstance(shape, Tube) else max(shape.w, shape.h) / 2
        xs, ys, zs = zip(shape.p0, shape.p1)
        return min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad, min(zs) - pad, max(zs) + pad
    if isinstance(shape, Sphere):
        x, y, z = shape.c
        r = shape.r
        return x - r, x + r, y - r, y + r, z - r, z + r
    pts = [p for r in shape.rings for p in r] if isinstance(shape, Loft) else shape.pts        # (a Quad, a Patch)
    xs, ys, zs = zip(*pts)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


# ---------------------------------------------------------------------------
# props for scale (also used inside the surroundings)
# ---------------------------------------------------------------------------

PROPS = {      # task 0155: the shapes are in core/props_detail.py (detailed and light); new kinds only at the end
    "PERSON": ("Person", "A person in work clothes, 1.75 m tall. Select it to choose the pose, height and clothes"),
    "CONTAINER": ("20 ft container", "A 20 ft shipping container, 6.06 × 2.44 × 2.59 m"),
    "PALLET": ("Euro pallet", "A euro pallet, 1.2 × 0.8 m, with two layers of taped boxes"),
    "BARRIER": ("Safety barrier", "A 2 m steel safety barrier with a red and white panel"),
    "IBC": ("IBC tank", "A 1,000 litre tank in a steel cage on a pallet, 1.2 × 1.0 × 1.16 m"),
    "GAS_RACK": ("Gas bottle rack", "A rack with four gas bottles, about 1.1 × 0.5 × 1.5 m"),
    "TOOL_TROLLEY": ("Tool trolley", "A workshop trolley with six drawers, 0.68 × 0.46 × 0.96 m"),
    "SPEED_BUMP": ("Speed bump", "A rubber speed bump in black and yellow, 3 m long, 0.5 m wide and 60 mm high. Wheels feel it"),
    "KERB": ("Kerb stones", "Three kerb stones in a row, 3 m long, 0.3 m wide and 120 mm high. Wheels feel them"),
    "LAMP_MAST": ("Light mast", "A 12 m steel mast with two flood lights, for a yard or a quay. It gives no light itself"),   # task 0860h
}


def person() -> list:
    s: list = []
    for side in (-1, 1):
        x = 0.1 * side
        s.append(Box("mannequin", x, 0.04, 0.0, 0.11, 0.27, 0.08))
        s.append(Tube("mannequin", (x, 0.0, 0.06), (x, 0.0, 0.92), 0.068, 12))
        s.append(Tube("mannequin", (0.235 * side, 0.0, 1.42), (0.27 * side, 0.02, 0.84), 0.047, 10))
        s.append(Sphere("mannequin", (0.275 * side, 0.025, 0.8), 0.05, 8))
    s.append(Box("mannequin", 0.0, 0.0, 0.84, 0.36, 0.21, 0.2))
    s.append(Box("mannequin", 0.0, 0.0, 1.0, 0.42, 0.23, 0.46))
    s.append(Tube("mannequin", (-0.17, 0.0, 1.42), (0.17, 0.0, 1.42), 0.065, 10))
    s.append(Tube("mannequin", (0.0, 0.0, 1.45), (0.0, 0.0, 1.57), 0.052, 10))
    s.append(Sphere("mannequin", (0.0, 0.0, 1.675), 0.115, 14))
    return s


CONTAINER_SIZE = (6.058, 2.438, 2.591)


def container(colour: str = "container_blue") -> list:
    """20 ft container, doors at +x."""
    L, W, H = CONTAINER_SIZE
    f = 0.16
    s: list = [Box(colour, 0.0, 0.0, 0.03, L - 0.06, W - 0.06, H - 0.06)]
    for x in (-L / 2 + f / 2, L / 2 - f / 2):
        for y in (-W / 2 + f / 2, W / 2 - f / 2):
            s.append(Box("container_frame", x, y, 0.0, f, f, H))
    for z in (0.0, H - f):
        for y in (-W / 2 + f / 2, W / 2 - f / 2):
            s.append(Box("container_frame", 0.0, y, z, L - 2 * f, f, f))
        for x in (-L / 2 + f / 2, L / 2 - f / 2):
            s.append(Box("container_frame", x, 0.0, z, f, W - 2 * f, f))
    for y in (-0.9, -0.35, 0.35, 0.9):
        s.append(Tube("galvanized", (L / 2 + 0.02, y, 0.15), (L / 2 + 0.02, y, H - 0.15), 0.022, 8))
    return s


def pallet() -> list:
    s: list = []
    for y in (-0.35, 0.0, 0.35):
        s.append(Box("wood", 0.0, y, 0.0, 1.2, 0.1, 0.022))
        s.append(Box("wood", 0.0, y, 0.1, 1.2, 0.1, 0.022))
        for x in (-0.5275, 0.0, 0.5275):
            s.append(Box("wood", x, y, 0.022, 0.145, 0.1, 0.078))
    for x in (-0.5275, -0.26, 0.0, 0.26, 0.5275):
        s.append(Box("wood", x, 0.0, 0.122, 0.145 if abs(x) > 0.5 or x == 0 else 0.1, 0.8, 0.022))
    return s


PALLET_H = 0.144


def pallet_light() -> list:
    """The same pallet in fewer shapes (task 0815: the ones further off and in stacks): runners and top boards."""
    return ([Box("wood", 0.0, y, 0.0, 1.2, 0.1, 0.122) for y in (-0.35, 0.0, 0.35)]
            + [Box("wood", x, 0.0, 0.122, 0.145, 0.8, 0.022) for x in (-0.5275, -0.26, 0.0, 0.26, 0.5275)])


def pallet_load(rng: random.Random, max_h: float = 1.2, light: bool = False) -> list:
    """A pallet with boxes or a wrapped load on it."""
    s = pallet_light() if light else pallet()
    h = rng.uniform(0.45, max_h)
    if rng.random() < 0.5:
        s.append(Box("wrap", 0.0, 0.0, PALLET_H, 1.16, 0.78, h))
    else:
        rows = rng.choice((1, 2))
        bh = h / rows
        for k in range(rows):
            for x in (-0.3, 0.3):
                for y in (-0.2, 0.2):
                    s.append(Box("cardboard", x, y, PALLET_H + k * bh, 0.57, 0.38, bh - 0.004))
    return s


def barrier() -> list:
    s: list = []
    for x in (-0.95, 0.95):
        s.append(Box("galvanized", x, 0.0, 0.0, 0.08, 0.6, 0.04))
        s.append(Tube("barrier_frame", (x, 0.0, 0.04), (x, 0.0, 1.0), 0.024, 10))
    s.append(Tube("barrier_frame", (-0.95, 0.0, 1.0), (0.95, 0.0, 1.0), 0.024, 10))
    s.append(Tube("barrier_frame", (-0.95, 0.0, 0.25), (0.95, 0.0, 0.25), 0.02, 10))
    s.append(Box("barrier", 0.0, 0.0, 0.42, 1.8, 0.016, 0.42))
    return s


def prop_shapes(kind: str, lod: str = "DETAILED", **settings) -> list:
    """A prop's shapes (task 0155: ``core/props_detail.model``; the plain shapes below are its light versions)."""
    from . import props_detail
    return props_detail.model(kind, lod, **settings)


def plain_prop_shapes(kind: str) -> list:
    """The props of before task 0155 (the light container, pallet and barrier still use them)."""
    if kind == "PERSON":
        return person()
    if kind == "CONTAINER":
        return container()
    if kind == "PALLET":
        return pallet_load(random.Random(7), 0.9)
    if kind == "BARRIER":
        return barrier()
    raise KeyError(kind)


def prop_size(kind: str, **settings) -> tuple[float, float, float]:
    xs, ys, zs = [], [], []
    for sh in prop_shapes(kind, **settings):
        x0, x1, y0, y1, z0, z1 = footprint(sh)
        xs += [x0, x1]
        ys += [y0, y1]
        zs += [z0, z1]
    return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)


def prop_spot(index: int, machine: tuple, sizes: list[tuple[float, float]]) -> tuple[float, float]:
    """Where the n-th prop goes: in a row along the machine's right-hand (+x) side, front first.

    ``machine`` = (xmin, xmax, ymin, ymax) in world metres; ``sizes`` = (sx, sy) of props 0..index.
    """
    xmin, xmax, ymin, ymax = machine
    gap = 0.8
    y = ymin
    for i, (sx, sy) in enumerate(sizes):
        if i == index:
            return xmax + gap + sx / 2, y + sy / 2
        y += sy + 0.6
    raise IndexError(index)


# ---------------------------------------------------------------------------
# layouts
# ---------------------------------------------------------------------------


@dataclass
class Module:
    """Task 0362: a piece of the layout an assets pack may replace under the same key (0344 2.3) – ``place``d at its
    spot (a bench), or ``tile``d over its size (a floor). Its code shapes are ``parts[role][first:first + count]``."""
    key: str
    role: str
    x: float
    y: float
    z: float
    turn: float
    size: tuple                                   # (x, y, z) m of the code module
    tile: bool = False
    first: int = 0
    count: int = 0


@dataclass
class Copy:
    """Task 0637: one copy of a master (a rack bay, a rack's end frame) – ``Layout.masters[key]`` moved by (x, y, z),
    never turned. Its shapes are also in ``parts[role][first:first + count]`` (the layout written out, for readers
    that draw every shape); the app draws the master's mesh once and one object per copy on it."""
    key: str
    role: str
    x: float
    y: float
    z: float
    first: int = 0
    count: int = 0


@dataclass
class Layout:
    kind: str
    # role -> shapes. floor; shell (walls and roof, seen from inside only); structure; high (roof
    # trusses, crane: cast no shadow on the machine); contents; lights
    parts: dict = field(default_factory=dict)
    keepout: tuple = (1.0, 1.0, 1.0)             # half sizes x, y and the height kept free
    water_level: float | None = None             # z of the sea (None = no sea)
    extent: float = 50.0                         # radius that holds everything (camera clip)
    hall: tuple | None = None                    # (half x, half y, height) of a hall
    view_radius: float = 0.0                     # the default camera's side stays open this far
    roof_z: float = 0.0                          # halls: lowest point of the light lines (0 = no hall)
    floor: str = "CLEAN"                         # halls (task 0637): "USED" or "CLEAN"
    ship_words: list = field(default_factory=list)   # task 0837b: what the ship could not carry, in plain words
    standing: list = field(default_factory=list)     # task 0837b: boxes of the ship's deck cranes, nothing goes through them
    ship: object = None                          # task 0638: the vessel deck's ``core/ship_hull.Hull`` (look REAL)
    moored: object = None                        # task 0638: the vessel lying at the quay
    stand: object = None                         # task 0643: ``core/showroom.Stand``
    quay: object = None                          # task 0815: ``core/quay_place.Place`` (its road, ditch, drain)
    cars: list = field(default_factory=list)     # task 0836g: (x, y, turn, what) of the quay's plain vehicles, also when they are left out
    pad: tuple | None = None                     # task 0638: the gravel pad on the open ground (x, y, half x, half y)
    modules: list = field(default_factory=list)  # task 0362: Module rows (what a pack may replace)
    masters: dict = field(default_factory=dict)  # task 0637: key -> shapes at the origin (rack bays)
    copies: list = field(default_factory=list)   # task 0637: Copy rows (where the masters stand)

    def copy(self, key: str, role: str, x: float, y: float, z: float = 0.0) -> None:
        """Stand a copy of the master ``key`` at (x, y, z)."""
        shapes = place(self.masters[key], x, y, z)
        self.copies.append(Copy(key, role, float(x), float(y), float(z), len(self.parts.get(role, [])), len(shapes)))
        self.add(role, shapes)

    def add(self, role: str, shapes) -> None:
        self.parts.setdefault(role, []).extend(shapes)

    def module(self, key: str, role: str, shapes, x: float, y: float, z: float, turn: float, size: tuple,
               tile: bool = False, put: bool = False) -> bool:
        """Add a module's code shapes (``put`` = only if they keep the machine's space and the view free) and
        remember where it stands. Returns whether it was added."""
        first = len(self.parts.get(role, []))
        if put:
            if not self.put(role, shapes):
                return False
        else:
            self.add(role, shapes)
        self.modules.append(Module(key, role, float(x), float(y), float(z), float(turn),
                                   tuple(float(v) for v in size), tile, first, len(shapes)))
        return True

    def put(self, role: str, shapes) -> bool:
        """Add a group of shapes (one rack bay, one machine...) only if it keeps the machine's space and
        the camera's view free. Returns whether it was added."""
        if not self.fits(shapes):
            return False
        self.add(role, shapes)
        return True

    def fits(self, shapes) -> bool:
        return not (any(overlaps_keepout(sh, self.keepout) or blocks_view(sh, self) for sh in shapes) or runs_into(shapes, self.standing))

    def all_shapes(self):
        for shapes in self.parts.values():
            yield from shapes


def keepout_for(w: float, d: float, h: float) -> tuple[float, float, float]:
    clear = max(2.0, 0.25 * max(w, d))
    return w / 2 + clear, d / 2 + clear, h + max(1.5, 0.15 * h)


def tight_box(sh) -> tuple | None:
    """(x0, x1, y0, y1, z0, z1) round one shape, close to it (``footprint`` leaves room round it); None = not a simple one."""
    if isinstance(sh, Box):
        return sh.x - sh.sx / 2, sh.x + sh.sx / 2, sh.y - sh.sy / 2, sh.y + sh.sy / 2, sh.z, sh.z + sh.sz
    pts = (sh.p0, sh.p1) if hasattr(sh, "p0") else getattr(sh, "pts", None)
    if pts is None or not len(pts) or len(pts[0]) != 3:
        return None
    lo, hi = ([f(p[c] for p in pts) for c in range(3)] for f in (min, max))
    r = getattr(sh, "r", None) or max(getattr(sh, "w", 0.0), getattr(sh, "h", 0.0)) / 2
    n = max(1e-9, math.dist(lo, hi))
    pad = [r * math.sqrt(max(0.0, 1.0 - ((hi[c] - lo[c]) / n) ** 2)) for c in range(3)]      # (none along the bar itself)
    return lo[0] - pad[0], hi[0] + pad[0], lo[1] - pad[1], hi[1] + pad[1], lo[2] - pad[2], hi[2] + pad[2]


def runs_into(shapes, boxes, deep: float = 0.03) -> bool:
    """True if one of the shapes goes more than ``deep`` metres into one of the boxes."""
    if not boxes:
        return False
    return any(all(min(a[i + 1], b[i + 1]) - max(a[i], b[i]) > deep for i in (0, 2, 4))
               for a in map(tight_box, shapes) if a for b in boxes)


def overlaps_keepout(shape, keepout, tol: float = 1e-6) -> bool:
    kx, ky, kh = keepout
    x0, x1, y0, y1, z0, z1 = footprint(shape)
    if z1 <= 0.012 or z0 >= kh:                    # floor markings, or above the machine
        return False
    return x0 < kx - tol and x1 > -kx + tol and y0 < ky - tol and y1 > -ky + tol


def blocks_view(shape, lay: "Layout") -> bool:
    """True if the shape stands on the side the default camera looks from (front right: +x, -y),
    between the camera and the machine. Floor markings never block."""
    if lay.view_radius <= 0:
        return False
    kx, ky, _ = lay.keepout
    x0, x1, y0, y1, z0, z1 = footprint(shape)
    if z1 <= 0.012:
        return False
    if x1 < -0.3 * kx or y0 > 0.3 * ky:                # not in the front-right quarter
        return False
    nx, ny = max(x0, 0.0), min(y1, 0.0)                 # nearest point of the shape to the centre
    if x0 < 0 < x1:
        nx = 0.0
    if y0 < 0 < y1:
        ny = 0.0
    return math.hypot(nx, ny) < lay.view_radius


def _free(x, y, sx, sy, keepout, margin=0.0) -> bool:
    kx, ky, _ = keepout
    return abs(x) - sx / 2 >= kx + margin or abs(y) - sy / 2 >= ky + margin


def _steps(a: float, b: float, step: float) -> list[float]:
    n = max(1, int(round((b - a) / step)))
    return [a + (b - a) * i / n for i in range(n + 1)]


def _line(mat, x0, y0, x1, y1, width=0.1) -> Box:
    """Painted line on the floor (5 mm thick)."""
    length = math.hypot(x1 - x0, y1 - y0)
    return Box(mat, (x0 + x1) / 2, (y0 + y1) / 2, 0.0, length, width, 0.005, math.atan2(y1 - y0, x1 - x0))


def _rect_lines(mat, hx, hy, width=0.1) -> list:
    return [_line(mat, -hx, -hy, hx, -hy, width), _line(mat, -hx, hy, hx, hy, width),
            _line(mat, -hx, -hy + width / 2, -hx, hy - width / 2, width),
            _line(mat, hx, -hy + width / 2, hx, hy - width / 2, width)]


def build(kind: str, size: tuple[float, float, float], detail: str = "SIMPLE", water_level: float = 0.0,
          floor: str = "CLEAN", look: str = "PLAIN", hole: tuple | None = None, rim=None, sinks=(),
          things: float = 0.6, style: str = "WHITE", around: bool = False, aspect: float = 3.0,
          boxes=None, ship=None, cars: bool = True) -> Layout:
    """Layout of a built-in surrounding for a machine of ``size`` = (x, y, z) metres. ``floor`` (halls, task 0637):
    "USED" = the floor and its lines as in a workshop that is worked in, "CLEAN" = as new (the ids of before).
    ``look`` (task 0638, DECK and QUAY): "REAL" = a ship's hull under the deck, a quay with land behind it and a vessel
    alongside; "PLAIN" = the plain shapes of before. ``kind`` "GROUND" is the open ground under the sky. ``hole``: the
    rectangle of the Outdoor tab's terrain (x0, y0, x1, y1), left free; ``rim``: its height at (x, y); ``sinks``: floors
    of their own that lie on the ground (a workshop). ``things`` (task 0815, 0 … 1): how much stands on the real quay; ``cars`` False (task
    0836g): without its plain vehicles.
    ``ship`` (task 0837b): the real ship's ``core/ship_setup.Setup``; None = today's.
    ``style``, ``around``, ``aspect`` (task 0643, SHOWROOM): the stand's style, its counter and person, the logo's width
    to height, the machine's parts as boxes (what may hide the logo)."""
    w, d, h = (max(0.2, float(v)) for v in size)
    detailed = detail == "DETAILED"
    rng = random.Random(1234)
    lay = Layout(kind, keepout=keepout_for(w, d, h))
    lay.floor = floor if floor in floor_wear.FLOOR_CHOICES else "CLEAN"
    lay.view_radius = max(8.0, 2.6 * max(w, d, h))
    if kind == "SEA":
        lay.water_level = water_level
        lay.extent = SEA_RADIUS
    elif kind == "GROUND":
        _ground(lay, w, d, h, detailed, hole, rim, sinks)
    elif kind == "DECK":
        if look == "REAL":
            _ship_deck(lay, w, d, h, detailed, rng, ship or ship_setup.SHIP_TODAY)
        else:
            _deck(lay, w, d, h, detailed, rng)
    elif kind == "QUAY" and look == "REAL":
        _harbour(lay, w, d, h, detailed, rng, hole, rim, min(1.0, max(0.0, things)), ship or ship_setup.SHIP_TODAY, cars)
    elif kind == "QUAY":
        _quay(lay, w, d, h, detailed, rng)
    elif kind in HALL_KINDS:
        _hall(lay, kind, w, d, h, detailed, rng)
    elif kind == CRANE_HALL:
        from . import bg_workshop
        bg_workshop.layout(lay, (w, d, h), detailed)
    elif kind == "SHOWROOM":
        from . import showroom
        showroom.build(lay, w, d, h, detailed, style, around, aspect, boxes)
    else:
        raise KeyError(kind)
    return lay


# ---- offshore ----------------------------------------------------------------

FREEBOARD = 3.0      # vessel deck above the water
QUAY_HEIGHT = 3.0    # quay above the water


def _railing(mat, x0, y0, x1, y1, height=1.1, spacing=1.5) -> list:
    s: list = []
    n = max(1, int(round(math.hypot(x1 - x0, y1 - y0) / spacing)))
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        s.append(Tube(mat, (x, y, 0.0), (x, y, height), 0.03, 8))
    for z, r in ((height, 0.03), (height / 2, 0.022)):
        s.append(Tube(mat, (x0, y0, z), (x1, y1, z), r, 8))
    return s


def _container_stack(lay, rng, x, y, rows_x, cols_y, levels, rot=0.0) -> None:
    L, W, H = CONTAINER_SIZE
    colours = ["container_blue", "container_red", "container_green", "container_white", "container_grey"]
    for i in range(rows_x):
        for j in range(cols_y):
            for k in range(levels):
                col = rng.choice(colours)
                lx, ly = _rot(i * (L + 0.35), j * (W + 0.1), rot)
                lay.put("contents", recolor(place(container(), x + lx, y + ly, k * H, rot),
                                            {"container_blue": col}))


def _deck(lay: Layout, w, d, h, detailed, rng) -> None:
    kx, ky, kh = lay.keepout
    aft = max(10.0, kx + 6.0)              # deck behind the machine (+x, the stern)
    fwd = max(28.0, kx + 20.0)             # deck in front of it (-x), with containers
    hy = max(9.0, ky + 4.0)
    length = aft + fwd
    cx = (aft - fwd) / 2
    fb = FREEBOARD
    lay.water_level = -fb
    lay.extent = SEA_RADIUS
    lay.add("floor", [Box("deck", cx, 0.0, -0.3, length, 2 * hy, 0.3)])
    house = 12.0 if detailed else 0.0
    hull_len = length + house + 14.0
    hull_cx = cx - (house + 14.0) / 2
    lay.add("structure", [
        Box("hull", hull_cx, 0.0, -fb + 0.6, hull_len, 2 * hy + 0.3, fb - 0.9),
        Box("hull_red", hull_cx, 0.0, -fb - 5.0, hull_len, 2 * hy + 0.3, 5.6),
        Box("deck", -fwd - (house + 14.0) / 2, 0.0, -0.3, house + 14.0, 2 * hy, 0.3),
    ])
    # railings along both sides and the stern; walkway lines inside them
    xa, xf = aft, -fwd - house - 14.0
    rails = _railing("rail_yellow", xf, -hy + 0.08, xa - 0.08, -hy + 0.08)
    rails += _railing("rail_yellow", xf, hy - 0.08, xa - 0.08, hy - 0.08)
    rails += _railing("rail_yellow", xa - 0.08, -hy + 0.08, xa - 0.08, -2.5)
    rails += _railing("rail_yellow", xa - 0.08, 2.5, xa - 0.08, hy - 0.08)
    lay.add("structure", rails)
    lay.add("floor", [_line("line_yellow", xf + 1, -hy + 1.0, xa - 1, -hy + 1.0, 0.12),
                      _line("line_yellow", xf + 1, hy - 1.0, xa - 1, hy - 1.0, 0.12)])
    # containers ahead of the machine (-x)
    L, W, H = CONTAINER_SIZE
    x0 = -kx - 2.5 - L / 2
    if detailed:
        _container_stack(lay, rng, x0 - L - 0.4, -W - 0.05, 2, 2, 2)
        _container_stack(lay, rng, x0 - L - 0.4, hy - 2.5 - W, 2, 1, 1)
    else:
        _container_stack(lay, rng, x0, -W / 2 - 0.05, 1, 2, 1)
    if detailed:
        # deckhouse at the bow end, bitts along the sides
        hx0 = -fwd - house
        lay.add("structure", [Box("deckhouse", hx0 + house / 2 - 7.0, 0.0, 0.0, house, 2 * hy - 2.0, 7.5),
                              Box("deckhouse", hx0 + house / 2 - 8.0, 0.0, 7.5, house - 3.0, 2 * hy - 5.0, 3.0)])
        for z0 in (2.6, 5.3):
            lay.add("structure", [Box("glass_dark", hx0 + house / 2 - 7.0, 0.0, z0, house + 0.04, 2 * hy - 1.96, 1.1)])
        lay.add("structure", [Box("glass_dark", hx0 + house / 2 - 8.0, 0.0, 8.4, house - 2.96, 2 * hy - 4.96, 1.0)])
        for x in _steps(xf + 8, xa - 3, 9.0):
            for side in (-1, 1):
                y = side * (hy - 0.6)
                bitt = [Tube("bollard", (x - 0.35, y, 0.0), (x - 0.35, y, 0.6), 0.16, 12),
                        Tube("bollard", (x + 0.35, y, 0.0), (x + 0.35, y, 0.6), 0.16, 12),
                        Box("bollard", x, y, 0.0, 1.2, 0.5, 0.06)]
                lay.put("contents", bitt)


def _quay(lay: Layout, w, d, h, detailed, rng) -> None:
    kx, ky, kh = lay.keepout
    edge = ky + 5.0                      # the quay edge, behind the machine (+y)
    qx = max(45.0, kx + 30.0)
    land = max(40.0, ky + 30.0)
    lay.water_level = -QUAY_HEIGHT
    lay.extent = SEA_RADIUS
    lay.add("floor", [Box("concrete", 0.0, (edge - land) / 2, -9.0, 2 * qx, edge + land, 9.0)])
    lay.add("structure", [Box("kerb", 0.0, edge - 0.18, 0.0, 2 * qx, 0.36, 0.18)])
    lay.add("floor", [_line("line_yellow", -qx + 1, edge - 2.2, qx - 1, edge - 2.2, 0.15)])
    for x in _steps(-qx + 5, qx - 5, 14.0):
        b = [Tube("bollard", (x, edge - 0.9, 0.0), (x, edge - 0.9, 0.55), 0.24, 14),
             Tube("bollard", (x, edge - 0.9, 0.55), (x, edge - 0.9, 0.68), 0.34, 14)]
        lay.put("contents", b)
        lay.add("structure", [Box("rubber", x, edge + 0.2, -QUAY_HEIGHT - 0.6, 1.1, 0.4, QUAY_HEIGHT + 0.4)])
    if detailed:
        for y in (edge - 4.0, edge - 16.0):
            for xa, xb in ((-qx + 1, -kx - 0.5), (kx + 0.5, qx - 1)) if abs(y) < ky + 0.3 else ((-qx + 1, qx - 1),):
                lay.add("floor", [Box("rail_steel", (xa + xb) / 2, y, 0.0, xb - xa, 0.12, 0.005)])
        x0 = -kx - 10.0
        _container_stack(lay, rng, x0 - 12.0, -ky - 6.0, 2, 3, 3)
        _container_stack(lay, rng, x0 - 12.0, -ky - 6.0 - 3 * 2.6 - 4.0, 2, 2, 2)
        for x in (-qx + 12, qx - 12):
            lay.add("structure", [Tube("galvanized", (x, edge - 5.0, 0.0), (x, edge - 5.0, 18.0), 0.18, 10),
                                  Box("lamp_head", x, edge - 5.0, 18.0, 1.6, 0.8, 0.35)])
            lay.add("lights", [Box("light", x, edge - 5.0, 17.97, 1.4, 0.6, 0.03)])
        # a shed far behind (-y)
        lay.add("structure", [Box("wall_panel_out", -10.0, -land + 14.0, 0.0, 50.0, 18.0, 11.0)])
    else:
        _container_stack(lay, rng, -kx - 10.0 - CONTAINER_SIZE[0], -ky - 6.0, 1, 2, 2)


# ---- task 0638: the open ground, a real ship under the deck, a quay with life ------------------------------------

def _pad(lay: Layout, hole=None) -> tuple:
    """The gravel pad the machine stands on (x, y, half x, half y); none where a terrain is the floor."""
    kx, ky, _ = lay.keepout
    if hole is not None and hole[0] < 0.0 < hole[2] and hole[1] < 0.0 < hole[3]:
        return 0.0, 0.0, -1.0, -1.0
    return 0.0, 0.0, kx + 0.35 * max(kx, ky) + 2.0, ky + 0.35 * max(kx, ky) + 2.0


def _ground(lay: Layout, w, d, h, detailed, hole, rim, sinks) -> None:
    lay.extent = open_ground.RADIUS * 1.03
    lay.pad = _pad(lay, hole)
    holes = [hole] if hole is not None else []
    pts, quads = open_ground.mesh(holes, sinks, (hole, rim) if hole is not None and rim is not None else None)
    lay.add("floor", [Patch("open_ground", pts, quads)])
    clear = max(330.0, lay.view_radius * 1.6)
    lay.add("contents", [Loft("far_trees", r, closed=False, smooth=True)
                         for r in open_ground.tree_rows(holes, clear, 46 if detailed else 30)])


CRANES = {"NONE": 0, "ONE": 1, "TWO": 2}


def deck_ship(keepout: tuple, setup=ship_setup.SHIP_TODAY) -> tuple:
    """The ship under the machine: (hull, metres of deck behind the machine's middle, ahead of it, half its width, what
    was left out in words). Her own length (task 0837b) is met unless the machine needs more deck than that gives."""
    kx, ky, _kh = keepout
    if not setup.length:
        aft = max(10.0, kx + 6.0)
        hy = max(9.0, ky + 4.0)
        beam = 2 * hy + 0.3
        fore = 1.45 * beam                                 # the forecastle with the house, and the bow
        fwd = max(28.0, kx + 20.0, 4.2 * beam - fore - aft)
    else:
        beam = max(setup.length / ship_lines(setup.length)[0], 2 * (ky + 2.6) + 0.3)
        hy = (beam - 0.3) / 2
        fore = 1.45 * beam
        aft = max(min(10.0, 0.16 * setup.length), kx + 3.0)
        fwd = max(setup.length - fore - aft, kx + 5.0)
    if setup.house_at == "AFT":                            # the house behind the machine, a short forecastle ahead
        now, fore = aft + fwd + fore, 0.62 * beam
        behind = ship_hull.poop_for(beam, setup)
        aft = max(aft, kx + 5.0) + behind
        fwd = max(28.0 if not setup.length else kx + (14.0 if setup.helideck else 5.0), now - aft - fore)   # (the helideck over
        #                                                                        the bow reaches back over the working deck)
    length = aft + fwd + fore
    setup, words = ship_setup.fitted(setup, length)
    if setup.length and length > setup.length + 0.5:
        words.append(f"The machine needs a ship of {length:.0f} m")
    poop = ship_hull.poop_for(beam, setup) if setup.house_at == "AFT" else 0.0
    ship = ship_hull.Hull(length=length, beam=beam, depth=max(7.5, 0.42 * beam), freeboard=FREEBOARD, stern_x=aft,
                          fore_from=(aft + fwd) / length, poop=poop, setup=setup,
                          **({"coaming": 1.2} if setup.edge == "BULWARK" else {}))
    return ship, aft, fwd, hy, words


def ship_lines(length: float) -> tuple[float, float, float]:
    """Ordinary proportions for a length: (length / beam, depth, freeboard of the working deck)."""
    at = ((40.0, 4.2, 4.4, 2.0), (78.0, 4.59, 7.2, 3.7), (160.0, 5.5, 13.5, 5.6))
    v = min(at[-1][0], max(at[0][0], length))
    lo, hi = (at[0], at[1]) if v <= at[1][0] else (at[1], at[2])
    t = (v - lo[0]) / (hi[0] - lo[0])
    return tuple(lo[i] + (hi[i] - lo[i]) * t for i in (1, 2, 3))


def _ship_deck(lay: Layout, w, d, h, detailed, rng, setup=ship_setup.SHIP_TODAY) -> None:
    """The vessel deck on a real hull: the machine on the open working deck, the bow at -x, the house there or aft."""
    kx, ky, kh = lay.keepout
    lay.water_level = -FREEBOARD
    lay.extent = SEA_RADIUS
    ship, aft, fwd, hy, lay.ship_words = deck_ship(lay.keepout, setup)
    lay.ship, beam, setup = ship, ship.beam, ship.setup
    # (the hull's own paints; the deck's plates are the floor)
    decks = ship.decks(ship_hull.MATS)                     # (the raised decks are higher: no floor for the machine)
    low = [q for q in decks if q.mat == ship_hull.MATS["deck"] and max(p[2] for p in q.pts) < 0.01]
    lay.add("floor", low)
    lay.add("structure", [q for q in decks if q not in low])
    lay.add("structure", ship.shapes(deck=False))
    lay.add("structure", ship.house(detailed, ship.levels))
    lay.add("structure", ship.foredeck_gear())
    part, rail = ship.side_gear()
    lay.add("structure", [sh for sh in part if not overlaps_keepout(sh, lay.keepout)])
    stand = 0
    for group in ship.cranes(reach=ship.fore_s - ship.s_of(-kx) - 1.0):
        if not any(overlaps_keepout(sh, lay.keepout) for sh in group):
            lay.add("structure", group)
            lay.standing += [b for b in map(tight_box, group) if b]
            stand += 1
    for group in rail:                                      # (the cargo rail stops at a crane's foot)
        if not any(overlaps_keepout(sh, lay.keepout) for sh in group) and not runs_into(group, lay.standing):
            lay.add("contents", group)
    if stand < CRANES[ship.setup.crane_n]:
        lay.ship_words.append("No room for " + ("a second deck crane" if stand else "a deck crane") + " beside the machine")
    # rails on the side's low edge along the working deck and round the stern
    xf = aft - (ship.fore_s - 0.42 * beam)
    xa = aft - 1.2 if not ship.aft_house else aft - ship.poop - 0.42 * beam      # where the open deck's edge ends
    rails = []
    side = hy - 0.02
    if setup.edge == "RAIL":
        for y in (-side, side):
            rails += _railing("rail_yellow", xf, y, xa, y)
        if not ship.aft_house:
            rails += _railing("rail_yellow", aft - 0.1, -side + 1.0, aft - 0.1, -2.5)
            rails += _railing("rail_yellow", aft - 0.1, 2.5, aft - 0.1, side - 1.0)
    lay.add("structure", rails)
    after = aft - ship.poop                                # the working deck's after end
    lay.add("floor", [_line("line_worn", -fwd + 1, y, after - 1, y, 0.12) for y in (-hy + 1.4, hy - 1.4)])
    L, W, H = CONTAINER_SIZE
    x0 = -kx - 2.5 - L / 2
    if x0 - 1.5 * L - 0.4 > -fwd + 2.0 and hy > 8.0:       # (a small ship's deck has no room for them)
        if detailed:
            _container_stack(lay, rng, x0 - L - 0.4, -W - 0.05, 2, 2, 2)
            _container_stack(lay, rng, x0 - L - 0.4, hy - 3.0 - W, 2, 1, 1)
        else:
            _container_stack(lay, rng, x0, -W / 2 - 0.05, 1, 2, 1)
    for x in _steps(-fwd + 6, after - 4, 9.0 if detailed else 14.0):
        for y in (-hy + 0.75, hy - 0.75):
            lay.put("contents", [Tube("bollard", (x - 0.35, y, 0.0), (x - 0.35, y, 0.6), 0.16, 12),
                                 Tube("bollard", (x + 0.35, y, 0.0), (x + 0.35, y, 0.6), 0.16, 12),
                                 Box("bollard", x, y, 0.0, 1.2, 0.5, 0.06)])
    for group in ship.deck_gear():                         # task 0815
        lay.put("contents", group)


def _sagging(mat, a, b, sag: float, r: float = 0.035, n: int = 10) -> list:
    """A line hanging from a to b (a parabola)."""
    pts = [tuple(a[i] + (b[i] - a[i]) * t - (4.0 * sag * t * (1.0 - t) if i == 2 else 0.0) for i in range(3))
           for t in (k / n for k in range(n + 1))]
    return [Tube(mat, p, q, r, 6) for p, q in zip(pts, pts[1:])]


def _shed(x, y, sx, sy, height) -> list:
    """A harbour shed, long along y: panel walls, a low gable roof, gates towards the quay (+x)."""
    ridge = height + 0.09 * sx
    x0, x1, y0, y1 = x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2
    s = [Box("wall_panel_out", x, y, 0.0, sx, sy, height), Box("plinth", x, y, 0.0, sx + 0.12, sy + 0.12, 0.9)]
    s.append(Loft("roof_out", [[(x0 - 0.5, yy, height - 0.02), (x1 + 0.5, yy, height - 0.02), (x, yy, ridge)]
                               for yy in (y0 - 0.5, y1 + 0.5)], closed=True, smooth=False))
    n = max(2, int(sy / 12.0))
    for i in range(n):
        yy = y0 + (i + 0.5) * sy / n
        s.append(Box("gate", x1 + 0.03, yy, 0.0, 0.14, 5.0, min(5.6, height - 1.5)))
        s.append(Box("lamp_head", x1 + 0.35, yy, min(5.6, height - 1.5) + 0.5, 0.7, 0.3, 0.2))
    s.append(Box("glass_dark", x1 + 0.02, y, height - 1.35, 0.08, sy - 3.0, 0.7))
    return s


def quay_ship(kx: float, edge: float, setup=ship_setup.SHIP_TODAY) -> tuple:
    """The vessel alongside: (hull, what was left out in words). The house stays clear of the machine's back: forward
    with the bow at -x, aft with the stern at -x (she lies the other way round)."""
    length = setup.length or 78.0
    ratio, depth, freeboard = ship_lines(length)
    beam = 17.0 if not setup.length else length / ratio
    setup, words = ship_setup.fitted(setup, length)
    fore = -(kx + 13.0)                                    # where the house's deck steps down to the working deck
    more = {"coaming": 1.2} if setup.edge == "BULWARK" else {}
    y, z = edge + 1.05 + beam / 2 + 0.2, freeboard - QUAY_HEIGHT
    if setup.house_at == "AFT":
        poop = ship_hull.poop_for(beam, setup)
        return ship_hull.Hull(length=length, beam=beam, depth=depth, freeboard=freeboard, stern_x=fore - poop, y=y, z=z, bow=1,
                              fore_from=max(0.80, (poop + 6.0) / length), poop=poop, setup=setup, **more), words
    return ship_hull.Hull(length=length, beam=beam, depth=depth, freeboard=freeboard, stern_x=fore + 0.56 * length, y=y, z=z,
                          fore_from=0.56, setup=setup, **more), words


MOORED_MAX = 38.0          # m: with a model whose half length is more, the berth stays free (a ship lies there itself)


def _harbour(lay: Layout, w, d, h, detailed, rng, hole=None, rim=None, things: float = 0.6,
             setup=ship_setup.SHIP_TODAY, cars: bool = True) -> None:
    """The quay: used concrete that breaks off into gravel and weeds, a vessel alongside on its lines, sheds to the
    side, a fence with a gate, a road into the land behind (task 0815: ``things`` = how much stands there)."""
    import numpy as np
    kx, ky, kh = lay.keepout
    edge = ky + 5.0
    qx = max(62.0, kx + 48.0)
    land = max(40.0, ky + 32.0)
    berth = kx <= MOORED_MAX
    if berth:                                               # task 0837b: a longer ship gets a longer quay
        ship, lay.ship_words = quay_ship(kx, edge, setup)
        ends = (ship.stern_x, ship.world(ship.length, 0.0, 0.0)[0])
        qx = max(qx, *(abs(v) + 0.5 for v in ends)) if setup.length or setup.house_at == "AFT" else qx
    lay.water_level = -QUAY_HEIGHT
    lay.extent = SEA_RADIUS
    coast = edge - 12.0
    if hole is not None and not (hole[0] < qx and hole[2] > -qx and hole[1] < edge and hole[3] > -land):
        slab_hole = None
    else:
        slab_hole = hole
    # the quay's top (a terrain is left free), its wall and its ends
    xs = [-qx, qx] + ([v for v in (slab_hole[0], slab_hole[2]) if -qx < v < qx] if slab_hole else [])
    ys = [-land, edge] + ([v for v in (slab_hole[1], slab_hole[3]) if -land < v < edge] if slab_hole else [])
    xs, ys = sorted(set(xs)), sorted(set(ys))
    top = []
    for xa, xb in zip(xs, xs[1:]):
        for ya, yb in zip(ys, ys[1:]):
            cx, cy = (xa + xb) / 2, (ya + yb) / 2
            if slab_hole and slab_hole[0] < cx < slab_hole[2] and slab_hole[1] < cy < slab_hole[3]:
                continue
            top.append(Quad("quay_used", ((xa, ya, 0.0), (xb, ya, 0.0), (xb, yb, 0.0), (xa, yb, 0.0))))
    lay.add("floor", top)
    lay.add("structure", [Quad("quay_wall", ((qx, edge, -9.0), (-qx, edge, -9.0), (-qx, edge, 0.0), (qx, edge, 0.0))),
                          Quad("quay_wall", ((-qx, edge, -9.0), (-qx, coast - 1, -9.0), (-qx, coast - 1, 0.0),
                                             (-qx, edge, 0.0))),
                          Quad("quay_wall", ((qx, coast - 1, -9.0), (qx, edge, -9.0), (qx, edge, 0.0),
                                             (qx, coast - 1, 0.0)))])
    # the land behind and beside it, and the stone slope down to the water
    q = lay.quay = quay_place.place_for(kx, ky, edge, qx, land)
    away = -(max(qx, lay.view_radius) + 26.0)               # the sheds: never between a camera and the machine
    shed_y = coast - 8.0 - 29.0                             # (on the land, not over the water)
    yard = (away - 14.0, min(shed_y - 33.0, -land), -qx, coast - 3.0)

    def meets(x0, y0, x1, y1):
        return hole is not None and hole[0] < x1 and hole[2] > x0 and hole[1] < y1 and hole[3] > y0

    def stand(role, group, only_ask: bool = False) -> bool:
        """A group of things, where neither the machine, the camera's view nor a terrain wants the place."""
        f = [footprint(sh) for sh in group]
        if meets(min(v[0] for v in f), min(v[2] for v in f), max(v[1] for v in f), max(v[3] for v in f)):
            return False
        return lay.fits(group) if only_ask else lay.put(role, group)
    round_it = (-qx - 14.0, -land - 14.0, qx + 14.0, coast)
    edged, yarded = not meets(*round_it), not meets(*yard)
    holes = [(-qx, -land, qx, edge + 1.0)] + ([hole] if hole is not None else [])
    ditch = None
    if hole is None:
        ditch = (q.ditch_y, quay_place.DITCH_DEEP, float(q.road_at(q.ditch_y)))
    else:
        q.ditch_y = 1.0e6
    pts, quads = open_ground.mesh(holes, ([round_it] if edged else [])
                                  + ([(yard[0] - 9.0, yard[1] - 9.0, yard[2], coast)] if yarded else []),
                                  (hole, rim) if hole is not None and rim is not None else None, coast=coast, ditch=ditch)
    lay.add("floor", [Patch("quay_land", pts, quads)])
    if edged:                                               # no straight cut: slabs that go on, slabs that are gone
        lay.add("floor", [Patch("quay_used", a, b, smooth=False) for a, b in quay_place.broken_edge(q, coast)])
        lay.add("contents", [s for s in quay_place.rubble(q, coast, 70 if detailed else 40) + quay_place.weeds(q, coast, 60 if detailed else 40)
                             if not overlaps_keepout(s, lay.keepout)])
    if yarded:
        x0, y0, x1, y1 = yard
        lay.add("floor", [Quad("quay_used", ((x0, y0, -0.015), (x1, y0, -0.015), (x1, y1, -0.015), (x0, y1, -0.015)))]
                + [Patch("quay_used", a, b, smooth=False) for a, b in quay_place.broken_edge(q, coast, 819, yard, -0.015)])
    lay.pad = (0.0, (coast - land) / 2 - 5.0, qx + 13.0, (coast + land) / 2 + 9.0)
    for side in (-1, 1):
        run = [qx * side] + [side * float(v) for v in np.geomspace(qx + 6.0, open_ground.RADIUS * 0.98, 46)]
        rings = []
        for i, x in enumerate(run):
            z = open_ground.RIM * max(0.0, (math.hypot(x, coast) - open_ground.RIM_FROM)
                                      / (open_ground.RADIUS - open_ground.RIM_FROM)) ** 2
            wave = 1.2 * math.sin(i * 1.9) + 0.035 * (abs(x) - qx) * (0.5 + 0.5 * math.sin(x / 170.0))
            rings.append([(x, coast, z), (x, coast + 1.2, z + 0.35), (x, coast + 4.5 + 0.6 * wave, z - 1.4),
                          (x, coast + 11.0 + wave, z - 5.0)])
        lay.add("floor", [Loft("riprap", rings if side < 0 else rings[::-1], closed=False, smooth=False)])
    # the edge: kerb, bollards, fenders, ladders, the worn line
    lay.add("structure", [Box("kerb", 0.0, edge - 0.18, 0.0, 2 * qx, 0.36, 0.18)])
    lay.add("floor", [_line("line_worn", -qx + 1, edge - 2.2, qx - 1, edge - 2.2, 0.15)])
    posts = _steps(-qx + 5, qx - 5, 14.0)
    for x in posts:
        lay.put("contents", [Tube("bollard", (x, edge - 0.9, 0.0), (x, edge - 0.9, 0.55), 0.24, 14),
                             Tube("bollard", (x, edge - 0.9, 0.55), (x, edge - 0.9, 0.68), 0.34, 14)])
        lay.add("structure", [Tube("rubber", (x + 2.0, edge + 0.5, -QUAY_HEIGHT - 0.3), (x + 2.0, edge + 0.5, -0.4),
                                   0.5, 14)]
                + [Beam("bollard", (x + 2.0 + dx, edge + 0.02, -0.12), (x + 2.0 + dx * 0.4, edge + 0.5, -0.42), 0.05, 0.05)
                   for dx in (-0.5, 0.5)])                      # its chains
    for y in (edge - 4.0, edge - 16.0):
        for xa, xb in ((-qx + 1, -kx - 0.5), (kx + 0.5, qx - 1)) if abs(y) < ky + 0.3 else ((-qx + 1, qx - 1),):
            lay.add("floor", [Box("rail_steel", (xa + xb) / 2, y, 0.0, xb - xa, 0.12, 0.005)])
    # the vessel alongside (not where a terrain lies over the water)
    if berth and not (hole is not None and hole[3] > edge + 0.5 and hole[0] < qx and hole[2] > -qx):
        lay.moored, beam, length, setup = ship, ship.beam, ship.length, ship.setup

        def x_of(s_):
            return ship.world(s_, 0.0, 0.0)[0]
        lay.add("structure", ship.shapes() + ship.house(detailed, ship.levels) + ship.foredeck_gear())
        part, crates = ship.side_gear()
        cranes = ship.cranes()
        lay.standing += [b for g in cranes for b in map(tight_box, g) if b]
        lay.add("structure", part + [sh for g in crates if not runs_into(g, lay.standing) for sh in g] + [sh for g in cranes for sh in g])
        near = -(beam / 2 - 0.75)
        sy, up = ship.y, ship.z - 0.7                       # (the heights below are for a deck 0.7 m over the quay)
        begin = 1.2 if not ship.aft_house else ship.poop + 0.42 * beam
        if setup.edge == "RAIL":
            rail = []
            for y in (sy - beam / 2 + 0.05, sy + beam / 2 - 0.05):
                rail += [r for r in place(_railing("rail_yellow", x_of(ship.fore_s - 0.42 * beam), y, x_of(begin), y), 0, 0, ship.z)]
            lay.add("structure", rail)

        def bollard(x):
            return min(posts, key=lambda v: abs(v - x))
        high = ship.foredeck + 0.1 if ship.aft_house else 0.6           # the after lines' height above her deck
        lines = [((x_of(2.0), sy + near, ship.z + high), x_of(-13.0)), ((x_of(3.0), sy + near, ship.z + high), x_of(24.0)),
                 ((x_of(ship.fore_s + 0.5), sy + near, 4.1 + up), x_of(ship.fore_s - 22.0)),
                 ((x_of(length - 12.0), sy - ship.half_at(length - 12.0, ship.foredeck) + 0.4, 4.4 + up), x_of(length + 6.0))]
        for a, to in lines:
            b = (bollard(max(-qx + 5, min(qx - 5, to))), edge - 0.9, 0.42)
            if abs(b[0] - a[0]) > 2.0:
                lay.add("contents", _sagging("rope", a, b, 0.35 + 0.012 * abs(b[0] - a[0])))
        # cargo on its open deck, and the gangway
        room = ship.fore_s - ship.poop
        first = 9.0 if not ship.aft_house else ship.poop + 8.0
        for i in range(3 if detailed else 2):
            if first + 6.6 * i + 4.0 > ship.fore_s - (9.0 if setup.length else 0.0) or beam < 11.0:
                continue
            box = recolor(place(container(), x_of(first + 6.6 * i), sy + 2.0 * (i % 2) - 1.0, ship.z),
                          {"container_blue": ("container_white", "container_red", "container_blue")[i]})
            if not runs_into(box, lay.standing):
                lay.add("contents", box)
        gx = x_of(ship.fore_s - min(6.5, 0.45 * room)) if not ship.aft_house else x_of(ship.poop + 0.42 * beam + 2.0)
        a, b = (gx, sy - beam / 2 + 0.4, ship.z + ship.coaming + 0.07), (gx, edge - 3.0, 0.06)
        lay.put("contents", [Beam("galvanized", a, b, 0.9, 0.08)]
                + [Beam("galvanized", (gx + dx, a[1], a[2] + 1.0), (gx + dx, b[1], b[2] + 1.0), 0.05, 0.05)
                   for dx in (-0.45, 0.45)]
                + [Beam("galvanized", (gx + dx, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t),
                        (gx + dx, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + 1.0), 0.05, 0.05)
                   for dx in (-0.45, 0.45) for t in (0.0, 0.33, 0.66, 1.0)])
    # sheds and stacks to the side, never between a camera and the machine
    if not meets(away - 12.0, shed_y - 29.0, away + 12.0, shed_y + 29.0):
        lay.add("structure", _shed(away, shed_y, 24.0, 58.0, 9.5))
    if not meets(away - 62.0, shed_y - 26.0, away - 28.0, shed_y + 20.0):
        lay.add("structure", _shed(away - 45.0, shed_y - 3.0, 30.0, 46.0, 12.0))
    x0 = -kx - 10.0
    if detailed:
        _container_stack(lay, rng, x0 - 12.0, -ky - 6.0, 2, 3, 3)
        _container_stack(lay, rng, x0 - 12.0, -ky - 6.0 - 3 * 2.6 - 4.0, 2, 2, 2)
        for i in range(5):
            lay.put("contents", place(pallet_load(rng), -kx - 3.4 - 1.7 * (i % 3), ky - 1.0 - 1.4 * (i // 3), 0.0, 0.1 * i))
    else:
        _container_stack(lay, rng, x0 - CONTAINER_SIZE[0], -ky - 6.0, 1, 2, 2)
    for k in range(3):                                      # rows of containers in the yard by the sheds
        for lv in range(2 + k % 2):
            for j in range(3):
                col = rng.choice(("container_blue", "container_red", "container_grey", "container_green"))
                stand("contents", recolor(place(container(), away + 17.0 + 6.5 * k, -land + 4.0 + 2.55 * j, lv * CONTAINER_SIZE[2]),
                                          {"container_blue": col}))
    _quay_things(lay, q, kx, ky, stand, things, detailed, rng, away, coast, ditch is not None, cars)
    for x in (-qx + 12, qx - 12):
        lay.add("structure", [Tube("galvanized", (x, edge - 7.0, 0.0), (x, edge - 7.0, 18.0), 0.18, 10),
                              Box("lamp_head", x, edge - 7.0, 18.0, 1.6, 0.8, 0.35)])
        lay.add("lights", [Box("light", x, edge - 7.0, 17.97, 1.4, 0.6, 0.03)])
    trees = open_ground.tree_rows([hole] if hole is not None else [], max(330.0, lay.view_radius * 1.6),
                                  40 if detailed else 26, coast=coast)
    # (none on the road, and none in the ditch)
    trees = [r for r in trees if all(abs(p[0] - float(q.road_at(p[1]))) > 16.0 for ring in r for p in ring[2:3])]
    lay.add("contents", [Loft("far_trees", r, closed=False, smooth=True) for r in trees])


def _quay_things(lay: Layout, q, kx, ky, stand, amount: float, detailed: bool, rng, away: float, coast: float, land_free: bool, cars: bool = True) -> None:
    """Task 0815: what makes the quay a place where people work, ``amount`` 0 (nothing) … 1; the most telling first."""
    Q = quay_place
    turn = math.pi / 2
    if land_free:                                           # trees along the road and the ditch: land, not "things"
        for tree in Q.tree_line(q, 16 if detailed else 9):
            stand("contents", tree)
    if amount <= 0.0:
        return
    for bay in Q.fence(q, away - 66.0, max(q.qx + 16.0, lay.view_radius + 6.0), coast - 2.0):
        stand("contents", bay)
    stand("contents", Q.gate(q))
    stand("contents", Q.gatehouse(q))
    for x in [q.road_x + 9.0 + 36.0 * i for i in range(-1, 5)]:
        if x < q.qx - 4.0 and stand("contents", [Tube("galvanized", (x, -q.land + 2.0, 0.0), (x, -q.land + 2.0, 14.0), 0.14, 10),
                                                 Box("plinth", x, -q.land + 2.0, 0.0, 0.7, 0.7, 0.35),
                                                 Box("lamp_head", x, -q.land + 2.4, 14.0, 0.6, 1.3, 0.22)]):
            lay.add("lights", [Box("light", x, -q.land + 2.4, 13.97, 0.45, 1.1, 0.03)])
    # (shapes, x, y, turned): in the order they come as the slider goes up
    row = -q.land + 5.0
    parked = [("van", (), -kx - 15.0, ky - 0.6, 0.06), ("forklift", (), -kx - 9.6, ky - 1.9, 0.12),
              ("pickup", ("cabinet_red",), q.road_x + 16.0, row, turn + 0.03), ("flatbed", (), q.road_x + 1.7, -q.land + 13.0, turn),
              ("van", ("machine_blue",), q.road_x + 19.4, row, turn - 0.02), ("pickup", (), -kx - 28.0, ky + 0.4, math.pi + 0.08),
              ("pickup", ("deckhouse",), q.road_x + 26.2, row, turn), ("van", ("cabinet_grey",), away + 18.0, coast - 22.0, 0.05),
              ("pickup", ("lamp_head",), q.road_x + 29.5, row, turn + 0.02), ("flatbed", ("machine_blue",), q.qx - 14.0, -q.land + 16.0, turn)]
    for what, look, x, y, a in parked[:math.ceil(amount * (len(parked) if detailed else 6))]:
        if stand("contents", place(getattr(Q, what)(*look), x, y, 0.0, a), not cars):
            lay.cars.append((x, y, a, what))                # task 0836g: "Change them to real vehicles" puts those here
    n = int(round(amount * (22 if detailed else 8)))
    for i in range(n):                                      # pallets: beside the stacks and along the back
        if i % 2:
            x, y = -kx - 9.0 - 1.6 * (i // 2 % 5), -q.land + 8.0 + 1.5 * (i // 10)
        else:
            x, y = q.road_x + 36.0 + 1.6 * (i // 2 % 6), -q.land + 3.2 + 1.5 * (i // 12)
        if rng.random() < 0.35:                             # empty ones, stacked
            stand("contents", [s for k in range(rng.randint(3, 7)) for s in place(pallet_light(), x, y, k * PALLET_H, 0.03 * (k % 3))])
        else:
            stand("contents", place(pallet_load(rng, light=True), x, y, 0.0, rng.uniform(-0.08, 0.08)))
    for i in range(int(round(amount * 6))):                 # barriers beside the drain, where the paving is being mended
        stand("contents", place(barrier(), -kx - 27.0 + 2.2 * (i % 3), q.drain_y - 3.0 - 2.6 * (i // 3), 0.0, 0.05 * i))


# ---- halls ---------------------------------------------------------------------

HALL_FLOORS = {"FACTORY": "floor_epoxy", "CNC": "floor_epoxy_green", "ASSEMBLY": "floor_concrete",
               "WAREHOUSE": "floor_concrete"}


def hall_floor(kind: str, floor: str = "CLEAN") -> str:
    """The floor material of a hall: today's clean one, or (task 0637) its used twin under a new id."""
    clean = HALL_FLOORS[kind]
    return floor_wear.USED[clean] if floor == "USED" else clean


def hall_size(kind: str, w: float, d: float, h: float) -> tuple[float, float, float]:
    kx, ky, kh = keepout_for(w, d, h)
    extra_x = {"FACTORY": 10.0, "CNC": 14.0, "ASSEMBLY": 14.0, "WAREHOUSE": 14.0}[kind]
    extra_y = {"FACTORY": 7.0, "CNC": 9.0, "ASSEMBLY": 9.0, "WAREHOUSE": 11.0}[kind]
    hx = max(18.0, kx + extra_x)
    hy = max(12.0, ky + extra_y)
    min_h = {"FACTORY": 7.0, "CNC": 7.5, "ASSEMBLY": 11.0, "WAREHOUSE": 10.0}[kind]
    return hx, hy, max(min_h, kh + 2.5)


def _hall(lay: Layout, kind: str, w, d, h, detailed, rng) -> None:
    kx, ky, kh = lay.keepout
    hx, hy, hh = hall_size(kind, w, d, h)
    lay.hall = (hx, hy, hh)
    lay.extent = max(hx, hy, hh) * 1.5
    lay.module("floor", "floor", [Box(hall_floor(kind, lay.floor), 0.0, 0.0, -0.2, 2 * hx, 2 * hy, 0.2)],
               0.0, 0.0, 0.0, 0.0, (2 * hx, 2 * hy, 0.2), tile=True)
    line = floor_wear.USED["line_yellow"] if lay.floor == "USED" else "line_yellow"

    # walls and roof: panels facing inwards (seen from outside they are see-through)
    def wall(x0, y0, x1, y1, z0, z1, mat, inset=0.0):
        nx, ny = -(y1 - y0), x1 - x0              # inward normal of the wall when walked anticlockwise
        n = math.hypot(nx, ny)
        ox, oy = nx / n * inset, ny / n * inset
        # corner order: up first, then along, so the front side (right-hand rule) faces inwards
        return Quad(mat, ((x0 + ox, y0 + oy, z0), (x0 + ox, y0 + oy, z1), (x1 + ox, y1 + oy, z1),
                          (x1 + ox, y1 + oy, z0)))

    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    shell = []
    for i in range(4):
        (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
        shell.append(wall(x0, y0, x1, y1, 0.0, hh, "wall_panel"))
        shell.append(wall(x0, y0, x1, y1, 0.0, 1.4, "wall_dado", 0.01))
        if detailed and kind != "WAREHOUSE" and abs(x1 - x0) > 1:
            for xa in _steps(x0 + 3 * (1 if x1 > x0 else -1), x1 - 3 * (1 if x1 > x0 else -1), 6.0)[:-1]:
                xb = xa + 4.0 * (1 if x1 > x0 else -1)
                shell.append(wall(xa, y0, xb, y1, hh - 3.0, hh - 1.6, "window", 0.02))
    shell.append(Quad("roof", ((-hx, -hy, hh), (-hx, hy, hh), (hx, hy, hh), (hx, -hy, hh))))
    # roller door in the far end wall (-x)
    door_w, door_h = min(6.0, hy), min(5.5, hh - 1.5)
    shell.append(wall(-hx, door_w / 2 + 2, -hx, -door_w / 2 + 2, 0.0, door_h, "door", 0.03))
    lay.add("shell", shell)

    # columns along the long walls, trusses across
    xs = _steps(-hx, hx, 7.5 if kind != "WAREHOUSE" else 9.0)
    structure = []
    for x in xs:
        xc = max(-hx + 0.25, min(hx - 0.25, x))
        for y in (-hy + 0.25, hy - 0.25):
            structure.append(Box("steel_column", xc, y, 0.0, 0.36, 0.36, hh))
    lay.add("structure", structure)
    depth = 1.6 if detailed else 0.6
    bottom = hh - depth
    roof = []
    for x in xs[1:-1]:
        if detailed:
            roof += _truss(x, hy, hh - 0.12, bottom)
        else:
            roof.append(Beam("steel_column", (x, -hy, hh - 0.35), (x, hy, hh - 0.35), 0.22, 0.6))
    if detailed:
        for y in _steps(-hy + 2, hy - 2, 3.0):
            roof.append(Beam("steel_column", (-hx, y, hh - 0.08), (hx, y, hh - 0.08), 0.12, 0.16))
    lay.add("high", roof)

    # light lines under the roof (and skylight strips in detailed halls)
    lights = []
    z_light = max(kh + 0.3, (bottom if detailed else hh - 0.7) - 0.6)
    for y in _steps(-hy + 3.0, hy - 3.0, 5.0 if detailed else 7.0):
        lights.append(Box("light", 0.0, y, z_light, 2 * hx - 3.0, 0.12, 0.05))
        lights.append(Box("light_housing", 0.0, y, z_light + 0.05, 2 * hx - 3.0, 0.16, 0.08))
        for x in _steps(-hx + 2.0, hx - 2.0, 6.0):
            lights.append(Tube("galvanized", (x, y, z_light + 0.13), (x, y, hh - 0.1), 0.004, 4))
    if detailed:
        for y in (-hy / 2, hy / 2):
            for xa in xs[:-1]:
                xb = xa + (xs[1] - xs[0])
                lights.append(Quad("skylight", ((xa + 0.6, y - 1.0, hh - 0.02), (xa + 0.6, y + 1.0, hh - 0.02),
                                                (xb - 0.6, y + 1.0, hh - 0.02), (xb - 0.6, y - 1.0, hh - 0.02))))
    lay.add("lights", lights)
    lay.roof_z = z_light

    # floor markings: the machine's area, and walkways along it
    marks = _rect_lines(line, kx, ky, 0.1)
    for y in (ky + 2.6, -(ky + 2.6)):
        if abs(y) < hy - 1.5:
            marks.append(_line(line, -hx + 1.0, y, hx - 1.0, y, 0.1))
    lay.add("floor", marks)

    {"FACTORY": _factory, "CNC": _cnc, "ASSEMBLY": _assembly, "WAREHOUSE": _warehouse}[kind](
        lay, hx, hy, hh, detailed, rng)
    if kind in ("ASSEMBLY", "CNC") or (detailed and kind == "WAREHOUSE"):
        _crane(lay, hx, hy, hh, detailed)


def _truss(x, hy, top, bottom) -> list:
    s = [Beam("steel_column", (x, -hy, top), (x, hy, top), 0.16, 0.2),
         Beam("steel_column", (x, -hy, bottom), (x, hy, bottom), 0.14, 0.16)]
    ys = _steps(-hy, hy, 2.0)
    for i, y in enumerate(ys):
        s.append(Beam("steel_column", (x, y, bottom), (x, y, top), 0.08, 0.08))
        if i + 1 < len(ys):
            a, b = (bottom, top) if i % 2 == 0 else (top, bottom)
            s.append(Beam("steel_column", (x, y, a), (x, ys[i + 1], b), 0.07, 0.07))
    return s


def _wall_slots(hx, hy, keepout, depth, length, gap, sides=("+y", "-y")) -> list[tuple[float, float, float]]:
    """Spots (x, y, rot) for things standing along the long walls, facing the hall, outside the keep-out."""
    spots = []
    for side in sides:
        sign = 1.0 if side == "+y" else -1.0
        y = sign * (hy - 0.6 - depth / 2)
        for x in _steps(-hx + 2.0 + length / 2, hx - 2.0 - length / 2, length + gap):
            if _free(x, y, length, depth, keepout, 0.3):
                spots.append((x, y, 0.0 if sign > 0 else math.pi))
    return spots


def machine_tool(rng: random.Random) -> list:
    """Generic CNC machining centre, front (door window) towards -y. About 3.4 × 2.6 × 2.8 m."""
    L = rng.choice((2.8, 3.2, 3.6))
    s = [Box("machine_dark", 0.0, 0.0, 0.0, L + 0.2, 2.4, 0.35),
         Box("machine_body", 0.0, 0.0, 0.35, L, 2.2, 2.25),
         Box("machine_body", -L / 4, 0.25, 2.6, L / 2, 1.4, 0.3),
         Box("glass_dark", -0.15, -1.105, 1.05, L * 0.45, 0.02, 0.95),
         Box("machine_blue", 0.0, -1.11, 2.3, L, 0.02, 0.18),
         Box("machine_dark", L / 2 + 0.25, -1.0, 1.1, 0.12, 0.5, 0.7),
         Tube("galvanized", (L / 2 + 0.25, -0.75, 0.35), (L / 2 + 0.25, -0.75, 1.1), 0.03, 8),
         Box("machine_dark", L / 2 - 0.4, 1.4, 0.0, 0.7, 0.6, 1.0)]
    return s


def _cnc(lay, hx, hy, hh, detailed, rng) -> None:
    spots = _wall_slots(hx, hy, lay.keepout, 3.0, 4.0, 2.0)
    if not detailed:
        spots = sorted(spots, key=lambda p: abs(p[0]))[:4]
    for x, y, rot in spots:
        lay.put("contents", place(machine_tool(rng), x, y, 0.0, rot))
    # tool cabinets and racks at the end walls
    for x in (-hx + 1.0, hx - 1.0):
        n = 6 if detailed else 3
        for i in range(n):
            y = -1.0 * n / 2 + i * 1.0
            lay.put("contents", [Box("cabinet_red" if detailed and i % 2 else "cabinet_grey", x, y, 0.0, 0.6, 0.9, 1.0)])
    if detailed:
        for x in (-hx + 3.5, hx - 3.5):
            for y in (-hy / 3, hy / 3):
                lay.put("contents", _shelf(x, y, 2.0, 0.6, 2.2, rng))


def _shelf(x, y, length, depth, height, rng, rot=math.pi / 2) -> list:
    s = []
    for dx in (-length / 2 + 0.03, length / 2 - 0.03):
        for dy in (-depth / 2 + 0.03, depth / 2 - 0.03):
            s.append(Box("rack_blue", dx, dy, 0.0, 0.05, 0.05, height))
    for z in (0.15, height * 0.4, height * 0.7, height - 0.03):
        s.append(Box("galvanized", 0.0, 0.0, z, length, depth, 0.025))
        if z < height - 0.1:
            for bx in (-length / 3, 0.0, length / 3):
                if rng.random() < 0.7:
                    s.append(Box("cardboard" if rng.random() < 0.5 else "bin_blue", bx, 0.0, z + 0.025,
                                 length / 3.5, depth * 0.8, rng.uniform(0.15, 0.4)))
    return place(s, x, y, 0.0, rot)


def _bench(rng) -> list:
    s = [Box("bench_top", 0.0, 0.0, 0.85, 2.0, 0.8, 0.05)]
    for x in (-0.95, 0.95):
        for y in (-0.35, 0.35):
            s.append(Box("machine_dark", x, y, 0.0, 0.05, 0.05, 0.85))
    s.append(Box("machine_dark", 0.0, 0.0, 0.15, 1.9, 0.7, 0.03))
    s.append(Box("machine_dark", 0.7, -0.3, 0.9, 0.18, 0.12, 0.15))       # vice
    s.append(Box("cabinet_red", -0.6, 0.0, 0.18, 0.55, 0.6, 0.6))         # drawers
    return s


def _factory(lay, hx, hy, hh, detailed, rng) -> None:
    spots = _wall_slots(hx, hy, lay.keepout, 0.7, 1.0, 0.2, sides=("+y",))
    take = spots[: (12 if detailed else 4)]
    for x, y, rot in take:
        lay.put("contents", place([Box("cabinet_grey", 0.0, 0.0, 0.0, 0.8, 0.6, 2.0),
                                   Box("machine_dark", 0.0, -0.31, 1.2, 0.25, 0.02, 0.35)], x, y, 0.0, rot))
    if detailed:
        for x, y, rot in _wall_slots(hx, hy, lay.keepout, 0.8, 2.0, 1.5, sides=("-y",))[:4]:
            lay.module("bench", "contents", place(_bench(rng), x, y, 0.0, rot), x, y, 0.0, rot, (2.0, 0.8, 1.05),
                       put=True)
        # cable trays along both long walls
        for y in (-hy + 0.5, hy - 0.5):
            lay.add("high", [Box("galvanized", 0.0, y, 4.0, 2 * hx - 1.0, 0.3, 0.06)])


def _assembly(lay, hx, hy, hh, detailed, rng) -> None:
    spots = _wall_slots(hx, hy, lay.keepout, 0.8, 2.0, 2.5)
    for x, y, rot in spots[: (10 if detailed else 3)]:
        lay.put("contents", place(_bench(rng), x, y, 0.0, rot))
    kx, ky, _ = lay.keepout
    # pallets with parts and (detailed) welded frames waiting for assembly, in front of the end wall
    x = -kx - 3.0
    if x - 1.0 > -hx + 1.0:
        for i, y in enumerate((-2.0, 0.0, 2.0) if detailed else (-1.0, 1.0)):
            lay.put("contents", place(pallet_load(rng), x, y))
    if detailed:
        for i, x in enumerate((kx + 4.0, kx + 9.0)):
            if x + 2 < hx - 1:
                lay.put("contents", _frame(x, 0.0, 3.2, 2.0, 1.4))
        for x, y, rot in _wall_slots(hx, hy, lay.keepout, 0.5, 0.6, 6.0)[:6]:
            lay.put("contents", place([Box("cabinet_red", 0.0, 0.0, 0.1, 0.6, 0.45, 0.9),
                                       Box("machine_dark", 0.0, 0.0, 0.0, 0.55, 0.4, 0.1)], x, y - 1.2 * (1 if y > 0 else -1),
                                      0.0, rot))


def _frame(x, y, L, W, H) -> list:
    """A welded steel frame in red primer (a machine base being built)."""
    s = []
    for z in (0.0, H - 0.16):
        for yy in (-W / 2, W / 2):
            s.append(Beam("primer", (-L / 2, yy, z + 0.08), (L / 2, yy, z + 0.08), 0.16, 0.16))
        for xx in (-L / 2, 0.0, L / 2):
            s.append(Beam("primer", (xx, -W / 2, z + 0.08), (xx, W / 2, z + 0.08), 0.16, 0.16))
    for xx in (-L / 2, L / 2):
        for yy in (-W / 2, W / 2):
            s.append(Beam("primer", (xx, yy, 0.16), (xx, yy, H - 0.16), 0.16, 0.16))
    return place(s, x, y, 0.0)


def _crane(lay, hx, hy, hh, detailed) -> None:
    kx, ky, kh = lay.keepout
    zr = hh - 1.6
    s = [Beam("crane_yellow", (-hx, y, zr), (hx, y, zr), 0.3, 0.5) for y in (-hy + 0.6, hy - 0.6)]
    xc = -kx - 3.5 if -kx - 3.5 > -hx + 2.0 else hx - 4.0
    s.append(Beam("crane_yellow", (xc, -hy + 0.6, zr + 0.65), (xc, hy - 0.6, zr + 0.65), 0.7, 0.9))
    for y in (-hy + 0.6, hy - 0.6):
        s.append(Box("crane_yellow", xc, y, zr + 0.25, 3.0, 0.5, 0.5))
    s.append(Box("machine_dark", xc, -hy / 3, zr - 0.4, 1.3, 1.1, 0.6))
    hook = max(kh * 0.5, zr - 4.5)
    s.append(Tube("galvanized", (xc, -hy / 3, hook + 0.5), (xc, -hy / 3, zr - 0.4), 0.02, 6))
    s.append(Box("crane_yellow", xc, -hy / 3, hook, 0.4, 0.25, 0.5))
    lay.add("high", s)


RACK_BAY = 2.7                                    # m from upright to upright
RACK_VARIANTS = {True: 10, False: 5}              # bay variants a hall is made of (detailed, simple)
RACK_END = "rack end"


def _rack_load(rng: random.Random, max_h: float) -> list:
    """What stands on one pallet place of a rack: boxes, a wrapped load, a crate, bins, drums or empty pallets."""
    kind = rng.choice(("boxes", "boxes", "wrap", "wrap", "crate", "bins", "drums", "pallets"))
    h = rng.uniform(0.45, max_h)
    if kind == "pallets":
        s = []
        for k in range(rng.randint(2, max(2, min(4, int(max_h / PALLET_H))))):
            s += place(pallet(), rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), k * PALLET_H)
        return s
    s = pallet()
    if kind == "wrap":
        s.append(Box("wrap", 0.0, 0.0, PALLET_H, rng.uniform(1.0, 1.16), rng.uniform(0.7, 0.78), h))
    elif kind == "crate":
        w, d = rng.uniform(0.95, 1.15), rng.uniform(0.65, 0.78)
        s.append(Box("wood", 0.0, 0.0, PALLET_H, w, d, h))
        for x in (-w / 2 + 0.05, 0.0, w / 2 - 0.05):                      # battens on both long sides
            for y in (-d / 2 - 0.01, d / 2 + 0.01):
                s.append(Box("wood", x, y, PALLET_H, 0.09, 0.02, h))
    elif kind == "bins":
        rows = max(1, min(3, int(h / 0.3)))
        mat = rng.choice(("bin_blue", "bin_blue", "cabinet_red", "machine_dark"))
        for k in range(rows):
            for x in (-0.3, 0.3):
                for y in (-0.2, 0.2):
                    if k < rows - 1 or rng.random() < 0.85:
                        s.append(Box(mat, x, y, PALLET_H + k * 0.3, 0.56, 0.38, 0.29))
    elif kind == "drums":
        mat = rng.choice(("machine_blue", "container_blue", "machine_dark", "galvanized"))
        hd = min(0.88, max_h)
        for x in (-0.3, 0.3):
            s.append(Tube(mat, (x, 0.0, PALLET_H), (x, 0.0, PALLET_H + hd), 0.285, 14))
    else:
        rows = rng.choice((1, 2))
        bh = h / rows
        for k in range(rows):
            for x in (-0.3, 0.3):
                for y in (-0.2, 0.2):
                    if k == 0 or rng.random() < 0.8:                       # a top layer that was picked from
                        s.append(Box("cardboard", x, y, PALLET_H + k * bh, 0.57, 0.38, bh - 0.004))
    return place(s, rng.uniform(-0.03, 0.03), rng.uniform(-0.02, 0.02), 0.0, rng.uniform(-0.03, 0.03))


def _rack_frame(depth: float, height: float) -> list:
    """A rack's upright frame at x = 0: two posts on foot plates, tied by struts."""
    y = depth / 2 - 0.05
    s = []
    for yy in (-y, y):
        s.append(Box("rack_blue", 0.0, yy, 0.0, 0.09, 0.07, height + 0.3))
        s.append(Box("galvanized", 0.0, yy, 0.0, 0.14, 0.16, 0.008))
    n = max(2, int(round(height / 1.2)))
    for k in range(n + 1):
        z = 0.15 + k * (height - 0.05) / n
        s.append(Beam("rack_blue", (0.0, -y, z), (0.0, y, z), 0.03, 0.03))
        if k < n:
            z1 = 0.15 + (k + 1) * (height - 0.05) / n
            a, b = (-y, y) if k % 2 == 0 else (y, -y)
            s.append(Beam("rack_blue", (0.0, a, z), (0.0, b, z1), 0.03, 0.03))
    return s


def _rack_masters(lay, depth, levels, hh, fill, rng, count: int) -> list:
    """Task 0637: the bay variants a hall's racks are made of – each a bay round x = 0, y = 0 with its left upright
    frame, its beams and its own goods – and the frame that closes a row. Returns the bays' keys."""
    level_h = min(1.8, (hh - 1.5) / levels)
    height = level_h * levels
    fronts = (-depth / 2 + 0.05, depth / 2 - 0.05)
    lay.masters[RACK_END] = _rack_frame(depth, height)
    keys = []
    for v in range(count):
        bay = place(_rack_frame(depth, height), -RACK_BAY / 2, 0.0)
        for k in range(1, levels + 1):
            for yy in fronts:
                bay.append(Box("rack_orange", 0.0, yy, k * level_h - 0.12, RACK_BAY - 0.1, 0.05, 0.12))
        full = min(1.0, max(0.15, fill + rng.uniform(-0.3, 0.2)))          # a busy bay, a nearly empty one
        for k in range(levels):
            for px in (-0.65, 0.65):
                if rng.random() < full:
                    bay += place(_rack_load(rng, max(0.4, level_h - 0.35)), px, 0.0, k * level_h, math.pi / 2)
        key = f"rack bay {v + 1}"
        lay.masters[key] = bay
        keys.append(key)
    return keys


def _rack_row(lay, x0, x1, y, depth, levels, hh, keys, rng, beside=None) -> list:
    """A row of pallet racks along x, each bay a copy of one of the masters ``keys``; bays that would stand in the
    machine's space or in the camera's view are left out (with their uprights). No bay is the same as the one before
    it, the one before that, or the bay behind it in the row ``beside``. Returns the row's keys (None = left out)."""
    bay = RACK_BAY
    n = max(1, int((x1 - x0) // bay))
    x0 = (x0 + x1) / 2 - n * bay / 2
    height = min(1.8, (hh - 1.5) / levels) * levels
    row: list = [None] * n
    for i in range(n):
        xm = x0 + (i + 0.5) * bay
        probe = Box("rack_blue", xm, y, 0.0, bay + 0.1, depth, height + 0.3)
        if overlaps_keepout(probe, lay.keepout) or blocks_view(probe, lay):
            continue
        near = {row[j] for j in (i - 1, i - 2) if j >= 0}
        if beside is not None and i < len(beside):
            near.add(beside[i])
        free = [k for k in keys if k not in near] or keys
        row[i] = rng.choice(free)
        lay.copy(row[i], "contents", xm, y)
    for i in range(1, n + 1):                         # a bay brings its left frame: close the row's right ends
        if row[i - 1] and (i == n or not row[i]):
            lay.copy(RACK_END, "contents", x0 + i * bay, y)
    return row


def _warehouse(lay, hx, hy, hh, detailed, rng) -> None:
    kx, ky, kh = lay.keepout
    depth = 1.1
    aisle = 3.4
    levels = 4 if detailed else 3
    fill = 0.8 if detailed else 0.55
    keys = _rack_masters(lay, depth, levels, hh, fill, rng, RACK_VARIANTS[detailed])
    y = ky + 2.6 + 0.4 + depth / 2
    rows = 0
    while y + depth / 2 < hy - 0.8 and rows < (3 if detailed else 1):
        for sign in (1, -1):
            row = _rack_row(lay, -hx + 2.0, hx - 2.0, sign * y, depth, levels, hh, keys, rng)
            if detailed and y + depth * 1.5 + 0.1 < hy - 0.8:
                _rack_row(lay, -hx + 2.0, hx - 2.0, sign * (y + depth + 0.1), depth, levels, hh, keys, rng, row)
        y += (2 * depth + 0.1 if detailed else depth) + aisle
        rows += 1
    # pallets waiting on the floor near the machine
    for i, x in enumerate((kx + 1.5, kx + 3.0) if detailed else (kx + 1.5,)):
        if x + 0.6 < hx - 1:
            lay.put("contents", place(pallet_load(rng), -x, ky - 1.0, 0.0, math.pi / 2))
