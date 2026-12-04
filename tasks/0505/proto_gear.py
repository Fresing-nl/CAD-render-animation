"""Task 0505 prototype: "Make lifting gear…" – the logic without Blender (what a later core/lifting_own.py would hold).

* ``propose(parts)``: the item's top points (where it hangs) and bottom points (where loads hang from it) from the
  parts' round faces (the importer's axes) and names. ``parts`` = [Part(name, M 4x4 world m, axes [[o, d, r]] in the
  part's own frame (m), lo, hi = the part's world box, kind_hint)].
* ``checks(item)``: the plain-word checks of step 2.
* ``hang(top, cog)``: how far the item tilts hanging from its top point(s).
* ``item_data(...)``: today's library file (format 1.0, kinds spreader_beam / lifting_frame / lifting_tool) + the
  few fields this study proposes (``own``: where the numbers came from).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

# Words for a point, whole words, English / Dutch / German (CLAUDE.md 8: check all three languages)
HOOK_WORDS = ("HOOK", "HOOKS", "HAAK", "HAKEN", "HIJSHAAK", "LASTHAKEN", "KRANHAKEN", "LASHAAK")
EYE_WORDS = ("PADEYE", "PAD EYE", "LIFTING EYE", "LIFTING LUG", "LUG", "EYE", "OOG", "HIJSOOG", "OGEN", "OESE", "ÖSE",
             "ANSCHLAGOESE", "ANSCHLAGÖSE", "LASCHE", "ANSCHLAGLASCHE", "ANSCHLAGPUNKT", "LIFT POINT", "LIFTING POINT",
             "HIJSPUNT", "SHACKLE", "SLUITING", "SCHAKEL", "SCHÄKEL")
TOP_WORDS = ("TOP", "BOVEN", "OBEN")
# a hole that can take a shackle pin: Ø 16 … 260 mm (shackles 0.5 – 150 t: pin 7 … 120 mm, hole up to ~2 x pin)
HOLE_MIN, HOLE_MAX = 0.008, 0.13
LEVEL = math.radians(15.0)       # an axis within 15° of level
BAND = 0.25                      # the top / bottom quarter of the item's height


def _words(name: str) -> str:
    return " " + re.sub(r"[^A-ZÄÖÜ0-9]+", " ", name.upper()) + " "


def named(name: str, words) -> bool:
    w = _words(name)
    return any(f" {x} " in w for x in words)


@dataclass
class Part:
    name: str
    M: np.ndarray
    axes: list            # [(origin(3), dir(3), radius)] in the part's own frame, m
    lo: np.ndarray
    hi: np.ndarray
    mesh_points: np.ndarray | None = None   # world points (for a hook's lowest inner point)


@dataclass
class Point:
    p: tuple                       # world, m
    where: str                     # "top" / "bottom"
    part: str
    why: str                       # in words
    sure: bool = True              # ticked at the start
    wll: float | None = None       # t, the point's own (empty = the item's)
    hole: float = 0.0              # m, the hole's radius as read


@dataclass
class Proposal:
    top: list = field(default_factory=list)
    bottom: list = field(default_factory=list)
    left_out: list = field(default_factory=list)   # (part, why) – shown greyed, one click to add


def propose(parts: list) -> Proposal:
    lo = np.min([p.lo for p in parts], axis=0)
    hi = np.max([p.hi for p in parts], axis=0)
    H = float(hi[2] - lo[2])
    z_top, z_bot = hi[2] - BAND * H, lo[2] + BAND * H
    out = Proposal()
    for pt in parts:
        hook = named(pt.name, HOOK_WORDS)
        eye = named(pt.name, EYE_WORDS)
        level = []
        for o, d, r in pt.axes:
            d = np.asarray(d, float)
            dw = pt.M[:3, :3] @ d
            dw /= np.linalg.norm(dw)
            if abs(dw[2]) > math.sin(LEVEL):
                continue
            ow = (pt.M @ np.r_[o, 1.0])[:3]
            level.append((ow, dw, r))
        if hook and level:
            # a hook: the load hangs in the bowl – its round face's axis, the bar's inside at the bottom
            ow, dw, r = min(level, key=lambda a: a[0][2])
            cz = float(pt.lo[2])
            # the axis is the bowl's middle, r its major radius (the importer's torus); the bowl's lowest outside cz
            # gives the bar: inside bottom = cz + 2 x bar
            inner = float(cz + 2 * (ow[2] - r - cz)) if r else float(ow[2])
            q = ow + dw * float(((pt.lo + pt.hi) / 2 - ow) @ dw)      # the bowl's middle along its axis
            p = (float(q[0]), float(q[1]), inner)
            out.bottom.append(Point(p, "bottom", pt.name, "a hook (its name, its bowl's round face)"))
            continue
        holes = [(ow, dw, r) for ow, dw, r in level if HOLE_MIN <= r <= HOLE_MAX]
        for ow, dw, r in holes:
            # the middle of the hole along its axis: the part's box centre projected onto the axis
            c = (pt.lo + pt.hi) / 2
            p = ow + dw * float((c - ow) @ dw)
            z = float(p[2])
            where = "top" if z >= z_top else "bottom" if z <= z_bot else ""
            if not where:
                out.left_out.append((pt.name, f"a round hole Ø{2000 * r:.0f} mm at mid height – not at the top or "
                                              f"the bottom"))
                continue
            why = f"a round hole with a level axis, Ø{2000 * r:.0f} mm as read" + (" and its name" if eye else "")
            (out.top if where == "top" else out.bottom).append(
                Point(tuple(float(x) for x in p), where, pt.name, why, sure=True, hole=r))
        if eye and not holes and not hook:
            out.left_out.append((pt.name, "named like a lift point but no level round hole found: click its hole"))
    # several top holes in one plate (a yoke): only the one nearest over the CoG is ticked – done in pick_top()
    return out


def pick_top(top: list, cog) -> None:
    """Several top holes: tick the one most nearly over the CoG (a yoke's holes are alternatives, not all at once)."""
    if len(top) < 2:
        return
    parts = {t.part for t in top}
    if len(parts) > 1 and len(top) == len(parts):
        return                       # one hole per padeye: all used together (legs to each)
    best = min(top, key=lambda t: math.hypot(t.p[0] - cog[0], t.p[1] - cog[1]))
    for t in top:
        t.sure = t is best
        if t is not best:
            t.why += " – another hole of the same plate; the one over the centre of gravity is ticked"


def hang(top: list, cog) -> tuple[float, float]:
    """(tilt in degrees, horizontal offset in m) of the item hanging from its ticked top point(s), no load.
    One point: the CoG comes under it – the tilt is the angle the item turns; several points: legs to a hook over the
    CoG – no tilt (the legs take it), offset reported."""
    pts = [np.array(t.p) for t in top if t.sure]
    if not pts:
        return 0.0, 0.0
    c = np.array(cog, float)
    if len(pts) == 1:
        v = c - pts[0]
        off = math.hypot(v[0], v[1])
        tilt = math.degrees(math.atan2(off, max(1e-9, -v[2])))
        return tilt, off
    m = np.mean(pts, axis=0)
    return 0.0, math.hypot(c[0] - m[0], c[1] - m[1])


def checks(top, bottom, wll_t, mass_t, cog, item_wll_points=None) -> list[tuple[str, str]]:
    """(level, words): 'red' refuses Use once / Save, 'amber' is said and allowed."""
    out = []
    tt = [t for t in top if t.sure]
    bb = [b for b in bottom if b.sure]
    if not wll_t:
        out.append(("red", "Type the WLL from the item's plate or certificate – the app never guesses it."))
    if not tt:
        out.append(("red", "Pick where it hangs: at least one top point (click in its hole)."))
    if not bb:
        out.append(("red", "Pick where loads hang from it: at least one bottom point."))
    if tt and bb:
        zt = min(t.p[2] for t in tt)
        for b in bb:
            if b.p[2] >= zt:
                out.append(("red", f"'{b.part}' is not below the top point: a load point must hang lower than where "
                                   f"the item hangs."))
    if tt:
        tilt, off = hang(tt, cog)
        if len(tt) == 1 and tilt > 2.0:
            out.append(("amber", f"Empty, it hangs {tilt:.1f}° tilted: its centre of gravity is {off * 1000:.0f} mm "
                                 f"beside the top eye. With the load it may hang level – the plan checks that."))
        if len(tt) > 1 and off > 0.1:
            out.append(("amber", f"Its centre of gravity is {off * 1000:.0f} mm off the middle of its top points: "
                                 f"the legs to them will not share equally."))
    if wll_t and bb:
        share = wll_t / len(bb)
        for b in bb:
            if b.wll is not None and b.wll < share - 1e-9:
                out.append(("amber", f"'{b.part}': its own WLL {b.wll:g} t is below its share of the item's "
                                     f"{wll_t:g} t ({share:.3g} t) – the plan limits the load to {b.wll * len(bb):g} t "
                                     f"when it hangs evenly."))
    if mass_t and wll_t and mass_t > 0.5 * wll_t:
        out.append(("amber", f"Its own mass {mass_t:.2f} t is more than half its WLL – check the WLL includes it "
                             f"or not (the plate says)."))
    return out


def item_data(kind, name, wll_t, mass_t, cog_local, top_local, bottom_local, height, source, picture=True,
              point_wll=None, made_from=None):
    """Today's library file (format 1.0): only fields that exist. Proposed additions are under ``own`` (a 1.1 field
    in the later task; an older app keeps it as an unknown field and reads the rest)."""
    lib_kind = {"spreader": "spreader_beam", "frame": "lifting_frame"}.get(kind, "lifting_tool")
    d = {"format": "fresing-lifting-equipment", "format_version": "1.0", "kind": lib_kind, "class": name[:24],
         "name": name, "units": {"mass": "t", "length": "m"}, "mass": round(mass_t, 4),
         "cog": [round(x, 4) for x in cog_local], "wll": wll_t, "charts": [], "sample": False, "source": source,
         "rigging": {"top": [[round(x, 4) for x in p] for p in top_local],
                     "bottom": [[round(x, 4) for x in p] for p in bottom_local],
                     "height": round(height, 3), "cog": [round(x, 4) for x in cog_local]}}
    if made_from:
        d["made_from"] = made_from
    own = {"tool": kind} if lib_kind == "lifting_tool" else {}
    if point_wll:
        own["point_wll"] = point_wll
    if own:
        d["own"] = own
    return d


def guess_kind(top: list, bottom: list) -> str:
    """The kind proposed from the points (the user can change it): several top holes in one part = a yoke; load points
    spread in plan (3 or more, not in a line) = a frame; 2 or more in a line = a spreader / lifting beam."""
    parts = [t.part for t in top]
    if len(top) > 1 and len(set(parts)) < len(parts):
        return "YOKE"
    b = np.array([p.p[:2] for p in bottom]) if bottom else np.zeros((0, 2))
    if len(b) >= 3:
        c = b - b.mean(0)
        s = np.linalg.svd(c, compute_uv=False)
        if s[-1] > 0.1 * s[0]:
            return "FRAME"
    return "SPREADER" if len(b) >= 2 else "TOOL"
