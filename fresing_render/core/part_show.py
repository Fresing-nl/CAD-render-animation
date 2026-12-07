"""Show a list row's parts in the 3D view (task 0476a, study 0476, owner's picks 4 Dec 2026) – no Blender.

A click on a list row (a paint group, a joint, a weld, a cable …) shows that row's parts as **a picture over the 3D
view, never a selection**, in the look the user chose for that **kind of list** (Fresing Settings > Colours > "Show a
row's parts"). This module holds what can be worked out without Blender:

* ``KINDS`` – the kinds of lists, one setting each, with the owner's standard look and the lists' words (the
  setting's tooltip). Task 0476b wires every list to its kind.
* ``LOOKS`` – the five looks every kind offers (+ ``SELECTION``, Structure's alone).
* ``plan`` – the size rules: what is drawn for a look at a row's size (triangles, sharp-edge pieces), and the label's
  note when a look was made simpler. ``EDGE_LIMIT`` / ``TRI_LIMIT`` are start values (study 0476, software drawing on
  a 4-core machine without a graphics card); the lead sets them from the owner's PC-check Heavy line on his RTX 3090.
* ``sharp_edges`` – the parts' CAD feature lines from a mesh's points and triangles (NumPy): edges where two triangles
  meet at more than ``SHARP_DEG``, plus open borders.
* ``label_text`` – "Boom · 3 parts · 1 hidden" (+ " · shown as boxes – too many to draw quickly").
* ``strength`` – the 0.6 s pulse at the start of a show (1.0 steady), skipped when one draw is slow (``PULSE_SLOW``).
* ``box_lines`` – the 12 edges of each part's box as line pieces.

Colours (``EDGE_HALO`` etc.) are screen values 0 … 1; the highlight colour itself comes from the user's settings
(``blender/app_colour``), never from here.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# ---------------------------------------------------------------------------
# the looks
# ---------------------------------------------------------------------------

TINT_EDGES, EDGES, TINT, SEE_THROUGH, FADED, SELECTION = "TINT_EDGES", "EDGES", "TINT", "SEE_THROUGH", "FADED", "SELECTION"

LOOKS = (   # key, title, tooltip
    (TINT_EDGES, "Tint + edges", "The parts tinted in the highlight colour and their sharp edges drawn as a line in it "
                                 "with a dark rim – through covers, fainter where a part is in front"),
    (EDGES, "Edges only", "Only the parts' sharp edges, as a line in the highlight colour with a dark rim (fainter "
                          "behind parts): no tint, so the paint shows exactly as it renders – for judging a colour"),
    (TINT, "Tint only", "The parts tinted in the highlight colour, no edges (the joint display before task 0476a)"),
    (SEE_THROUGH, "See-through", "The parts tinted, and where a part covers them their hidden share in the lighter "
                                 "shade through the cover"),
    (FADED, "Rest faded", "Everything else under a grey sheet, the row's parts drawn on top in their own colour. "
                          "Looks like a lesson pointing at a part"),
)
SELECTION_LOOK = (SELECTION, "Selection", "The parts are selected (Blender's own orange outline), as before. Where a "
                                          "selection cannot show – the Client view – the picture shows them as Tint "
                                          "+ edges")
LOOK_KEYS = tuple(k for k, _t, _d in LOOKS)
TITLES = {k: t for k, t, _d in (*LOOKS, SELECTION_LOOK)}


@dataclass(frozen=True)
class Kind:
    key: str                # the setting is ``part_show_<key>`` in the preferences
    name: str               # its title in Settings
    lists: str              # the lists it covers (the setting's tooltip)
    standard: str           # the owner's standard look (4 Dec 2026)
    selection: bool = False  # Selection may be chosen (Structure only)


KINDS = (
    Kind("structure", "Structure", "the 2 Structure tree", SELECTION, selection=True),
    Kind("groups", "Paint & look groups", "3 Looks: the groups, the sorting rules and the Find & sort results", EDGES),
    Kind("welds", "Welds & decals", "3 Looks: the welds and the decals", EDGES),
    Kind("joints", "Joints & mechanisms", "4 Motion: joints (riders in the lighter shade), mechanisms and cylinders",
         TINT_EDGES),
    Kind("lead", "Lead motions & steps", "the lead motions and their rows, and the steps of 6 Animation", TINT_EDGES),
    Kind("cables", "Cables, hoses & chains", "4 Motion: hoses and drag chains, cables (with their contacts and riders), "
                                             "drums (with their followers), tracks (with their wheels) and way covers "
                                             "(with their sections)", TINT_EDGES),
    Kind("cuts", "Cuts", "5 Scene & Render: the cuts", TINT_EDGES),
    Kind("lifting", "Lifting", "8 Lifting plan: cranes, loads and lift points", TINT_EDGES),
    Kind("visibility", "Visibility", "the visibility sets, and the vessel's parts that stay still and its thrusters",
         TINT_EDGES),
    Kind("single", "Single parts", "labels and picture cards, trails, milling bits, CNC tools and pockets, nozzles and "
                                   "person actions", TINT_EDGES),
)
BY_KEY = {k.key: k for k in KINDS}


def standard(kind: str) -> str:
    """The owner's standard look of ``kind`` (an unknown kind: Tint + edges)."""
    k = BY_KEY.get(kind)
    return k.standard if k is not None else TINT_EDGES


def drawn_look(look: str) -> str:
    """The look the picture draws: Selection is a selection, not a picture – where the picture is asked for anyway
    (the Client view, a member of a merged object) it is Tint + edges."""
    return TINT_EDGES if look not in LOOK_KEYS else look


def setting(kind: str) -> str:
    return "part_show_" + kind


# ---------------------------------------------------------------------------
# the size rules (owner 4 Dec 2026: "simpler looks as the row grows" – above the edge limit tint + boxes, never the
# tint alone: on 21,568 bolts a tint alone shows nothing from afar)
# ---------------------------------------------------------------------------

EDGE_LIMIT = 300_000        # sharp-edge line pieces of a row: above this no edges (study 0476: 25k lines cost 46 ms,
#                             555k ~1 s a redraw in software; the owner's Heavy line on his RTX 3090 sets it)
TRI_LIMIT = 6_000_000       # triangles of a row: above this only boxes (36,505 parts / 10.8 M triangles: 827 MB tinted,
#                             28 ms a redraw as boxes – study 0476, 100k ship)

TOO_MANY = "shown as boxes – too many to draw quickly"
TOO_MANY_EDGES = "edges as boxes – too many to draw quickly"


@dataclass(frozen=True)
class Plan:
    """What one show draws."""
    tint: bool = False          # the parts' triangles in the highlight colour
    edges: bool = False         # their sharp edges
    boxes: bool = False         # each part's box as lines
    through: bool = False       # See-through: the hidden share in the lighter shade through covers
    faded: bool = False         # Rest faded: a grey sheet over the rest, the parts on top in their own colour
    note: str = ""              # the label's note when the look was made simpler

    @property
    def simplified(self) -> bool:
        return bool(self.note)


def plan(look: str, tris: int, edges: int | None = None, edge_limit: int | None = None,
         tri_limit: int | None = None) -> Plan:
    """The size rules: ``look`` (a key of ``LOOKS``; Selection draws as Tint + edges) for a row of ``tris`` triangles
    and ``edges`` sharp-edge pieces (None: not counted – only asked when the look draws edges and the triangles are
    within the limit).

    =================  ====================  =========================  ====================
    look               up to the edge limit  above it, up to tri limit  above the tri limit
    =================  ====================  =========================  ====================
    Tint + edges       tint + edges          tint + boxes               boxes
    Edges only         edges                 boxes (never a tint)       boxes
    the other three    as chosen             as chosen                  boxes
    =================  ====================  =========================  ====================
    """
    el = EDGE_LIMIT if edge_limit is None else edge_limit
    tl = TRI_LIMIT if tri_limit is None else tri_limit
    look = drawn_look(look)
    if tris > tl:
        return Plan(boxes=True, note=TOO_MANY)
    many = edges is not None and edges > el
    if look == TINT_EDGES:
        return Plan(tint=True, boxes=True, note=TOO_MANY_EDGES) if many else Plan(tint=True, edges=True)
    if look == EDGES:
        return Plan(boxes=True, note=TOO_MANY) if many else Plan(edges=True)
    if look == SEE_THROUGH:
        return Plan(tint=True, through=True)
    if look == FADED:
        return Plan(faded=True)
    return Plan(tint=True)


def needs_edges(look: str) -> bool:
    """Does ``look`` draw edges (so the edge count must be known)?"""
    return drawn_look(look) in (TINT_EDGES, EDGES)


# ---------------------------------------------------------------------------
# geometry (NumPy)
# ---------------------------------------------------------------------------

SHARP_DEG = 30.0


def sharp_edges(co, tri, angle_deg: float = SHARP_DEG):
    """The feature lines of a mesh: ``co`` (V, 3) points, ``tri`` (T, 3) triangles (point indices). Returns (E, 2)
    point-index pairs: edges between two triangles that meet at more than ``angle_deg`` (their normals), edges with one
    triangle (open borders) and edges with more than two (non-manifold, shown). Each edge once."""
    tri = np.asarray(tri, dtype=np.int64).reshape(-1, 3)
    co = np.asarray(co, dtype=np.float64).reshape(-1, 3)
    if not len(tri):
        return np.empty((0, 2), np.int32)
    c = co[tri]
    n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    size = np.linalg.norm(n, axis=1)
    flat = size <= 1e-12 * max(float(np.max(size)), 1e-30)   # a sliver with no direction of its own: never "sharp"
    n /= np.maximum(size, 1e-30)[:, None]
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    f = np.tile(np.arange(len(tri)), 3)
    e.sort(axis=1)
    key = e[:, 0] * (len(co) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    key, e, f = key[order], e[order], f[order]
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    counts = np.diff(np.r_[starts, len(key)])
    keep = counts != 2                                   # borders and non-manifold edges
    two = np.flatnonzero(counts == 2)
    a, b = f[starts[two]], f[starts[two] + 1]
    bent = (np.einsum("ij,ij->i", n[a], n[b]) < np.cos(np.radians(angle_deg))) & ~flat[a] & ~flat[b]
    keep[two[bent]] = True
    return e[starts[keep]].astype(np.int32)


_BOX_EDGES = np.array([0, 1, 1, 2, 2, 3, 3, 0, 4, 5, 5, 6, 6, 7, 7, 4, 0, 4, 1, 5, 2, 6, 3, 7])


def box_lines(corners):
    """``corners`` (n, 8, 3) in Blender's ``bound_box`` order -> (n * 24, 3) line-piece ends of their 12 edges."""
    c = np.asarray(corners, dtype=np.float32).reshape(-1, 8, 3)
    return c[:, _BOX_EDGES].reshape(-1, 3)


def transform(points, m):
    """``points`` (n, 3) through the 4 x 4 matrix ``m`` (a nested list / array), float32 out."""
    m = np.asarray(m, dtype=np.float64)
    p = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    return (p @ m[:3, :3].T + m[:3, 3]).astype(np.float32)


# ---------------------------------------------------------------------------
# the label, the pulse
# ---------------------------------------------------------------------------

SEP = " · "


def count(n: int, one: str = "part") -> str:
    """'1 part', '21,568 parts' (``words.plural`` with thousands marked)."""
    from .words import _many
    return f"{n:,} {one if n == 1 else _many(one)}"


def label_text(name: str, n: int, hidden: int = 0, note: str = "") -> str:
    """"<row name> · n parts · m hidden" (+ " · <note>" when the look was made simpler). Hidden parts are counted,
    not drawn."""
    out = [name] if name else []
    out.append(count(n))
    if hidden:
        out.append(f"{hidden:,} hidden")
    if note:
        out.append(note)
    return SEP.join(out)


PULSE = 0.6                 # seconds: the parts brighten and settle once at the start, then stay steady
PULSE_TOP = 1.8             # the strength at the pulse's top
PULSE_SLOW = 0.1            # one draw of this show slower than this (s): no pulse. The pulse redraws the view ~25
#                             times a second for 0.6 s; a draw of 0.1 s would give < 10 pictures a second – a stutter,
#                             worse than no pulse – and it would hold up the user's next click for the whole 0.6 s
PULSE_STEP = 0.04           # seconds between two pulse redraws


def strength(t: float, pulse: bool = True) -> float:
    """1.0 steady; during the pulse (``t`` seconds after the show, ``pulse`` on) one smooth bump up to ``PULSE_TOP``
    and back."""
    if not pulse or t >= PULSE or t < 0:
        return 1.0
    import math
    return 1.0 + (PULSE_TOP - 1.0) * math.sin(math.pi * t / PULSE)


# ---------------------------------------------------------------------------
# drawing numbers
# ---------------------------------------------------------------------------

TINT_ALPHA = 0.45           # the tint over the parts (joint_show's MAIN_ALPHA)
RIDER_ALPHA = 0.25          # riders of a stack, in the lighter shade
THROUGH_ALPHA = 0.30        # See-through: the hidden share
EDGE_PX = 2.0               # the edge line
HALO_PX = 4.0               # its dark halo
BOX_PX = 1.5                # box lines (on a 3.5 px halo)
EDGE_HALO = (0x1A / 255, 0x20 / 255, 0x27 / 255, 0.55)     # Deep Charcoal #1A2027 at 55 %: dark whatever the colour
FAINT = 0.33                # "fainter behind": where a part is in front, about a third (as 0502's arrows)
SHEET = (0.23, 0.24, 0.25, 0.68)                            # Rest faded: the grey sheet over the rest
LABEL_PT = 13               # the label's text size at UI scale 1
LABEL_BOX = (0x1A / 255, 0x20 / 255, 0x27 / 255, 0.85)
LABEL_TEXT = (0.95, 0.95, 0.95, 1.0)
LABEL_TOP = 46              # px at UI scale 1 from the view's top edge to the label's top (below the header's buttons)


def pulse_colour(rgb, k: float) -> tuple:
    """The colour brightened by the pulse (``k`` = ``strength``): mixed towards white by up to 40 %."""
    t = max(0.0, min(1.0, (k - 1.0) / (PULSE_TOP - 1.0))) * 0.4
    return tuple(c + (1.0 - c) * t for c in rgb)
