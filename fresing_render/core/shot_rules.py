"""Task 0784 (study 0596's H0): three shots an experienced person would make, as the APP'S OWN RULES. No Blender here.

The rules are plain ranges from general practice of product photography and machine films (no one's work copied, no
named style). A project's own choices inside the ranges come from a seed made of its model's part names: the same
project always gets the same first three, "Three others" the next three. "More like this" / "Less like this" move the
middle of the ranges (``Taste``), never past a rule's edge.

Metres and degrees. Azimuth as the app's light (``core.studio.side_words``): 0 = right (+X), 90 = back (+Y),
180 = left, 270 = front (-Y).

  S1 three-quarter    A whole-machine shot looks at a corner, 25–45° off the front: two sides read.
  S2 eye height       Tall machines: the camera at 0.1–0.4 of their height (they look big). Long, low ones: 0.7–1.4
                      (the layout reads). Compact ones: 0.9–1.25. A detail: looking 5–20° down on it.
  S3 lens             35–50 mm in a place, 50–85 mm in a studio, 85–135 mm for a detail.
  S4 key light        From the side the camera is not on, 35–70° round from it and 25–45° high; the sun 70–120° round
                      and low (8–25°).
  S5 paint and metal  A soft studio or a sky to reflect, never a black void.
  S6 background       A neutral clearly darker or lighter than the paint, never the paint's own hue.
  S7 place            A machine over ~4 m may stand in a place that fits its use; a small one mostly in a studio. A place
                      the project already has stays.
  S8 framing          The machine fills 70–85 % of the picture (the direction that is full first), over its WHOLE
                      motion: ``framing`` + ``check_framing`` measure it on the finished camera.
  S9 sharpness        A little blur only behind a detail.
  S10 purpose         Each shot is there for something and says it (task 0852e): the whole machine; how far it goes, seen
                      across its travel (within 35° of square to it); close, what moves.
  A1–A5               Pacing, for later camera moves: ``motion_seconds``, ``orbit_seconds``, the holds.
"""
from __future__ import annotations

import colorsys
import hashlib
import math
import random
import re
from dataclasses import dataclass, field

import numpy as np

from . import ral, studio
from . import surroundings as env

KINDS = ("hero", "other", "detail")
# what a shot is for (task 0852e): (when the machine moves, when nothing moves)
PURPOSE = {"hero": ("Whole machine", "Whole machine"),
           "other": ("From the side: how far it goes", "Whole machine, the other side"),
           "detail": ("Close: what moves", "Close: a detail")}
NAMES = {"hero": ("whole machine", "whole machine"), "other": ("how far it goes", "other side"),
         "detail": ("close: what moves", "close: a detail")}            # the same in the camera list, where it must fit

STUDIO_LOOKS = ("PRODUCT", "DARK", "STUDIO", "WHITE")
SKY_LOOKS = ("SUN", "OVERCAST")
HALL_LOOKS = ("PRODUCT", "STUDIO")
STUDIO_PLACES = ("COLOR", "TRANSPARENT")
OWN = "OWN"                      # the light is the project's own (a 360° photo, the weather's sky): nothing proposed

BIG_M = 4.0                      # S7: over this a machine is "big"
FILL = (0.70, 0.85)              # S8
FILL_TOL = 0.01
OFF_FRONT = (25.0, 45.0)         # S1
OFF_ACROSS = (10.0, 35.0)        # S10: how far off square to the travel the side shot stands (a little depth)
APART = 60.0                     # S10: … and how far round from the first shot, so the two differ
DETAIL_LENS = (85.0, 135.0)
DETAIL_DOWN = (5.0, 20.0)
DETAIL_SIDE = (0.08, 0.25)       # a detail frames this share of the machine's longest side
PLAIN_PAINT = "#CBD0CC"          # no paint found: light grey

# S7: the places a use may stand in (a studio always)
PLACES = {"lifting": ("QUAY", "SKY"), "offshore": ("DECK", "QUAY", "SEA"), "factory": ("FACTORY", "ASSEMBLY"),
          "cnc": ("CNC", "FACTORY"), "product": ()}
# what a machine is for, by whole words of its part names (English, Dutch, German); the use with most words wins
USE_WORDS = {
    "lifting": "crane kraan kran boom giek ausleger hook haak haken hoist takel trolley jib pedestal luff luffing "
               "spreader sheave outrigger",
    "offshore": "vessel ship schip schiff deck hull carousel tensioner chute bulwark mooring winch lier rov subsea "
                "thruster bollard",
    "factory": "press pers presse conveyor transportband robot gripper grijper greifer pallet feeder palletizer",
    "cnc": "spindle spindel mill milling router vise vice bankschroef gantry portal toolholder tailstock chuck",
}
_USE = {w: use for use, words in USE_WORDS.items() for w in words.split()}


def use_of(names) -> str:
    """What the machine is for, from its part names ('product' when they do not say)."""
    votes: dict = {}
    for name in set(names):
        for w in set(re.findall(r"[a-zà-ÿ]+", str(name).lower())):
            use = _USE.get(w)
            if use:
                votes[use] = votes.get(use, 0) + 1
    return max(sorted(votes), key=votes.get) if votes else "product"


@dataclass
class Model:
    """What the rules need to know about a machine."""
    size: tuple                                  # x, y, z in metres, standing as it does now
    use: str = "product"
    paint: str = PLAIN_PAINT                     # the colour with the most surface ('#RRGGBB')
    project: str = ""                            # its part names: the seed
    place: str = ""                              # the place the project already stands in ('' = a studio: free)
    front_az: float = 270.0
    moves: bool = False                          # something on it moves (a film, or lead motions)
    travel_az: float | None = None               # which way its longest travel goes, seen from above (None: up, or none)

    @property
    def height(self) -> float:
        return self.size[2]

    @property
    def footprint(self) -> float:
        return max(self.size[0], self.size[1])

    @property
    def shape(self) -> str:
        if self.height > 1.2 * self.footprint:
            return "tall"
        if self.footprint > 1.8 * self.height:
            return "long"
        return "compact"


@dataclass
class Shot:
    kind: str                    # hero | other | detail
    azimuth: float               # where the camera stands
    height_share: float          # camera height as a share of the machine's height (a detail: 0, see ``down``)
    down: float                  # a detail: how far the camera looks down (deg)
    lens: int                    # mm (36 mm sensor)
    fill: float                  # S8: share of the picture
    light: str                   # PRODUCT | DARK | WHITE | STUDIO | SUN | OVERCAST | ''
    key_az: float
    key_el: float
    place: str                   # COLOR | TRANSPARENT | a place of core.surroundings | OWN
    background: str              # '#RRGGBB' for COLOR, else ''
    blur: str                    # NONE | LITTLE
    moves: bool = False          # it is there to show a movement (S10)

    @property
    def purpose(self) -> str:
        return PURPOSE[self.kind][0 if self.moves else 1]

    @property
    def name(self) -> str:
        return NAMES[self.kind][0 if self.moves else 1]

    def key(self):
        """What makes two shots look alike or not."""
        return (round(self.azimuth / 30) % 12, round(self.height_share * 4), round(self.lens / 20), self.light,
                self.place, self.background[:3])


# ------------------------------------------------------------------------------------------------ taste
def _clip(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))


@dataclass
class Taste:
    """What the user leans to, learned from More / Less like this: a shift of each range's middle, -1 … +1 of its
    width, and a weight per light look. Kept per user, never in a project."""
    height: float = 0.0          # low … high camera
    lens: float = 0.0            # wide … long
    dark: float = 0.0            # light … dark
    place: float = 0.0           # studio … place
    liked: dict = field(default_factory=dict)

    def learn(self, shot: Shot, model: Model, more: bool) -> None:
        k = 0.35 if more else -0.35
        if shot.kind != "detail":
            self.height = _clip(self.height + k * _where(shot.height_share, *height_band(model)))
        self.lens = _clip(self.lens + k * _where(shot.lens, *lens_band(shot.place, shot.kind)))
        if shot.place == OWN:
            return                                       # the light was not the shot's choice
        self.dark = _clip(self.dark + k * (1.0 if shot.light == "DARK" else -0.5))
        if not model.place:                              # (a place the project already had was no choice either)
            self.place = _clip(self.place + k * (1.0 if shot.place not in STUDIO_PLACES else -1.0))
        self.liked[shot.light] = max(0.05, min(20.0, self.liked.get(shot.light, 1.0) * (1.6 if more else 0.5)))

    def neutral(self) -> bool:
        return not (self.height or self.lens or self.dark or self.place or self.liked)

    def to_data(self) -> dict:
        return {"format": 1, "height": round(self.height, 4), "lens": round(self.lens, 4),
                "dark": round(self.dark, 4), "place": round(self.place, 4),
                "liked": {k: round(v, 4) for k, v in sorted(self.liked.items())}}

    @classmethod
    def from_data(cls, data) -> "Taste":
        """A taste from a file's data; anything that is not what it should be counts as neutral."""
        t = cls()
        if not isinstance(data, dict):
            return t
        for key in ("height", "lens", "dark", "place"):
            v = data.get(key)
            if _number(v):
                setattr(t, key, _clip(float(v)))
        liked = data.get("liked")
        if isinstance(liked, dict):
            t.liked = {k: max(0.05, min(20.0, float(v))) for k, v in liked.items()
                       if k in STUDIO_LOOKS + SKY_LOOKS and _number(v)}
        return t


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _where(x, lo, hi) -> float:
    """Where ``x`` lies in its band: -1 (low end) … +1 (high end)."""
    return _clip(2.0 * (x - lo) / max(1e-6, hi - lo) - 1.0)


# ------------------------------------------------------------------------------------------------ the ranges
def height_band(m: Model) -> tuple:
    return {"tall": (0.1, 0.4), "long": (0.7, 1.4), "compact": (0.9, 1.25)}[m.shape]


def lens_band(place: str, kind: str = "hero") -> tuple:
    if kind == "detail":
        return DETAIL_LENS
    return (50.0, 85.0) if place in STUDIO_PLACES else (35.0, 50.0)


def looks_of(place: str) -> tuple:
    if place == OWN:
        return ("",)
    if place in STUDIO_PLACES:
        return STUDIO_LOOKS
    return HALL_LOOKS if place in env.INDOOR_KINDS and place not in env.SKY_LIT else SKY_LOOKS


def _pick(rng, lo: float, hi: float, lean: float = 0.0) -> float:
    """A value in [lo, hi], most often near the middle moved by the taste's lean."""
    return rng.triangular(lo, hi, lo + (hi - lo) * (0.5 + 0.45 * _clip(lean)))


def _hsv(hexv: str):
    return colorsys.rgb_to_hsv(*ral.hex_to_rgb(hexv))


def background_for(paint: str, rng, dark: float = 0.0) -> str:
    """S6: a neutral with a hint of the paint's opposite hue, clearly lighter or darker than the paint."""
    h, s, v = _hsv(paint)
    if v >= 0.5:                                         # a light paint: a darker ground (a taste for dark: darker)
        val = min(rng.uniform(0.16, 0.32) - 0.08 * max(0.0, dark), v - 0.3)
    else:                                                # a dark paint: a lighter ground
        val = max(rng.uniform(0.70, 0.88), v + 0.3)
    sat = rng.uniform(0.02, 0.08) if s > 0.25 else rng.uniform(0.0, 0.03)
    return ral.rgb_to_hex(colorsys.hsv_to_rgb((h + 0.5) % 1.0, sat, _clip(val, 0.0, 1.0)))


# ------------------------------------------------------------------------------------------------ proposals
def seed_of(model: Model) -> int:
    return int(hashlib.sha256(model.project.encode("utf-8", "replace")).hexdigest()[:12], 16)


def propose(model: Model, taste: Taste | None = None, round_: int = 0) -> list:
    """The three shots of this project's round ``round_`` (0: the first three, 1: "Three others" …)."""
    taste = taste or Taste()
    rng = random.Random(seed_of(model) * 7919 + round_)
    side = rng.choice((-1, 1))                           # S1: which corner comes first
    places = PLACES.get(model.use, ())
    big = max(model.footprint, model.height) > BIG_M
    if model.place:
        place = place2 = model.place                     # S7: the user chose it already
    else:
        share = (0.65 if big else 0.25) + 0.3 * taste.place
        place = rng.choice(places) if places and rng.random() < share else "COLOR"
        place2 = "COLOR" if place != "COLOR" else (rng.choice(places) if places and big else "COLOR")
    light = _light(rng, taste, looks_of(place))
    hero = _shot("hero", model, rng, taste, side, place, light)
    looks2 = tuple(x for x in looks_of(place2) if x != light) or looks_of(place2)
    other = _shot("other", model, rng, taste, -side, place2, _light(rng, taste, looks2), beside=hero)
    detail = _shot("detail", model, rng, taste, side, place, light)
    return [hero, other, detail]


def next_round(model: Model, taste: Taste | None, start: int, seen=()) -> tuple:
    """(round, its three shots): the first round from ``start`` whose first shot does not look like one in ``seen``
    (``Shot.key``) – "Three others" are others."""
    for r in range(start, start + 12):
        shots = propose(model, taste, r)
        if shots[0].key() not in seen:
            return r, shots
    return start, propose(model, taste, start)


def _light(rng, taste: Taste, looks) -> str:
    weights = [taste.liked.get(x, 1.0) * (1.0 + 0.8 * taste.dark if x == "DARK" else 1.0) for x in looks]
    return rng.choices(looks, weights)[0]


def across(m: Model, first_az: float, off: float) -> float:
    """S10: where the side shot stands: ``off`` degrees off square to the longest travel, ``APART`` or more round from
    the first shot, as near the front as that allows."""
    lo, hi = OFF_ACROSS
    spots = [(m.travel_az + q + s * o) % 360.0 for o in (off, hi, lo) for q in (90.0, -90.0) for s in (1, -1)]
    good = [a for a in spots if _apart(a, first_az) >= APART - 1e-6]
    if not good:
        return max(spots, key=lambda a: _apart(a, first_az))
    return min(good, key=lambda a: round(_apart(a, m.front_az), 6))


def _shot(kind: str, m: Model, rng, taste: Taste, side: int, place: str, light: str, beside: Shot | None = None):
    az = (m.front_az + side * rng.uniform(*OFF_FRONT)) % 360.0
    if kind == "other" and m.travel_az is not None:
        az = across(m, beside.azimuth, rng.uniform(*OFF_ACROSS))
        side = 1 if (az - m.front_az + 180.0) % 360.0 - 180.0 >= 0.0 else -1
    share = down = 0.0
    if kind == "detail":
        down = rng.uniform(*DETAIL_DOWN)
    else:
        lo, hi = height_band(m)
        share = _pick(rng, lo, hi, taste.height)
        if beside is not None and abs(share - beside.height_share) < 0.25 * (hi - lo):
            # the second shot is a contrast to the first: another height, still inside the band
            mid = (lo + hi) / 2.0
            share = beside.height_share + (0.35 if beside.height_share < mid else -0.35) * (hi - lo)
            share = _clip(share, lo, hi)
    lens = round(_pick(rng, *lens_band(place, kind), taste.lens))
    if light == "SUN":                                   # the sun low and across
        key_az, key_el = az - side * rng.uniform(70.0, 120.0), rng.uniform(8.0, 25.0)
    else:
        key_az, key_el = az - side * rng.uniform(35.0, 70.0), rng.uniform(25.0, 45.0)
    ground = background_for(m.paint, rng, taste.dark + (0.6 if light == "DARK" else 0.0)) if place == "COLOR" else ""
    return Shot(kind, round(az, 2), round(share, 4), round(down, 1), lens, round(rng.uniform(0.71, 0.84), 3), light,
                round(key_az % 360.0, 1), round(key_el, 1), place, ground, "LITTLE" if kind == "detail" else "NONE",
                m.moves)


# ------------------------------------------------------------------------------------------------ the checks
def _apart(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def check(shot: Shot, m: Model) -> list:
    """Which rules a shot breaks, in words (empty: none). S8 is measured on the camera: ``check_framing``."""
    bad = []
    off = _apart(shot.azimuth, m.front_az)
    if shot.kind == "other" and m.travel_az is not None:
        square = min(_apart(shot.azimuth, m.travel_az + 90.0), _apart(shot.azimuth, m.travel_az - 90.0))
        if square > OFF_ACROSS[1] + 0.05:
            bad.append(f"S10: {square:.0f}° off square to the travel")
        off = OFF_FRONT[0]
    if shot.kind != "detail":
        if not OFF_FRONT[0] - 0.05 <= off <= OFF_FRONT[1] + 0.05:
            bad.append(f"S1: {off:.0f}° off the front")
        lo, hi = height_band(m)
        if not lo - 1e-3 <= shot.height_share <= hi + 1e-3:
            bad.append(f"S2: camera at {shot.height_share:.2f} of the height")
    elif not DETAIL_DOWN[0] - 0.1 <= shot.down <= DETAIL_DOWN[1] + 0.1:
        bad.append(f"S2: a detail seen {shot.down:.0f}° from above")
    lo, hi = lens_band(shot.place, shot.kind)
    if not lo <= shot.lens <= hi:
        bad.append(f"S3: {shot.lens} mm")
    if shot.light not in looks_of(shot.place):
        bad.append(f"S5: light {shot.light or 'none'} in {shot.place}")
    gap = _apart(shot.key_az, shot.azimuth)
    lo, hi, low, high = (70.0, 120.0, 8.0, 25.0) if shot.light == "SUN" else (35.0, 70.0, 25.0, 45.0)
    if not (lo - 0.2 <= gap <= hi + 0.2 and low - 0.1 <= shot.key_el <= high + 0.1):
        bad.append(f"S4: main light {gap:.0f}° round, {shot.key_el:.0f}° high")
    if shot.place == "COLOR":
        ph, ps, pv = _hsv(m.paint)
        bh, bs, bv = _hsv(shot.background)
        if abs(pv - bv) < 0.25:
            bad.append("S6: the background is as light as the paint")
        if ps > 0.25 and bs > 0.15 and min(abs(ph - bh), 1 - abs(ph - bh)) < 0.08:
            bad.append("S6: the background has the paint's own colour")
    if m.place and shot.place != m.place:
        bad.append("S7: not in the project's own place")
    if not m.place and shot.place not in ("COLOR",) + tuple(PLACES.get(m.use, ())):
        bad.append(f"S7: {shot.place} does not fit its use")
    if not FILL[0] <= shot.fill <= FILL[1]:
        bad.append(f"S8: asks for {shot.fill:.0%} of the picture")
    if (shot.blur != "NONE") != (shot.kind == "detail"):
        bad.append("S9: blur")
    return bad


def framing(points, eye, axes, lens: float, aspect: float, sensor: float = 36.0) -> tuple:
    """(share of the width, share of the height, reach) the world ``points`` take in the picture of a camera at ``eye``
    with ``axes`` (3 x 3, columns: right, up, back). Reach: 1 = a point on the picture's edge, inf = one behind it."""
    p = (np.asarray(points, float) - np.asarray(eye, float)) @ np.asarray(axes, float)
    if not len(p) or (p[:, 2] > -1e-6).any():
        return 0.0, 0.0, math.inf
    half = sensor / (2.0 * lens)                         # tan of half the angle of the picture's longer side
    hx, hy = (half, half / aspect) if aspect >= 1.0 else (half * aspect, half)
    u, v = p[:, 0] / -p[:, 2] / hx, p[:, 1] / -p[:, 2] / hy
    return float(np.ptp(u)) / 2.0, float(np.ptp(v)) / 2.0, float(max(np.abs(u).max(), np.abs(v).max()))


def check_framing(shares: tuple) -> list:
    """S8 on the finished camera (``framing`` of the whole motion's points)."""
    x, y, reach = shares
    if reach > 1.0:
        return ["S8: part of the machine is cut off"]
    full = max(x, y)
    if not FILL[0] - FILL_TOL <= full <= FILL[1] + FILL_TOL:
        return [f"S8: the machine fills {full:.0%} of the picture"]
    return []


DIFFER_ANGLE = 45.0              # degrees between two viewing directions
DIFFER_WIDTH = 2.0               # or: one picture shows this many times as much width as the other


def differ(a: tuple, b: tuple) -> bool:
    """Do two cameras show clearly different pictures? The measure: their viewing directions are ``DIFFER_ANGLE`` or more
    apart, or one shows ``DIFFER_WIDTH`` times the width of the other. ``a`` / ``b``: (viewing direction, width in m
    the picture shows at what it looks at)."""
    da, db = (np.asarray(x[0], float) / np.linalg.norm(x[0]) for x in (a, b))
    angle = math.degrees(math.acos(_clip(float(da @ db))))
    wide, narrow = max(a[1], b[1]), max(1e-9, min(a[1], b[1]))
    return angle >= DIFFER_ANGLE or wide / narrow >= DIFFER_WIDTH


# ------------------------------------------------------------------------------------------------ the detail
def detail_side(size, aspect: float) -> float:
    """The most a close-up may frame (m): half the width a whole-machine shot shows, so the two pictures ``differ``
    (seen at a corner the machine is about 0.7 x its length + its depth wide; a cube of this side fills the height)."""
    wide = max((size[0] + size[1]) * 0.7, size[2] * max(aspect, 1.0)) / 0.8
    return min(DETAIL_SIDE[1] * max(size), 0.23 * wide / max(aspect, 1.0))


def spots(centres, sizes, names, joints_at, side: float, plain=None) -> list:
    """Places on the machine worth a close-up, best first: [(score, centre, side in m, part indices)]. A spot is a
    corner of the machine with many different small parts, better still round a joint. ``centres`` (n, 3) and
    ``sizes`` (n) of the parts' boxes, ``names`` (n), ``joints_at`` (k, 3); ``side``: the most it frames
    (``detail_side``); ``plain`` (n): parts that make no picture by themselves (bolts, nuts). The part indices of a spot
    come biggest first."""
    centres, sizes = np.asarray(centres, float).reshape(-1, 3), np.asarray(sizes, float)
    if not len(centres):
        return []
    lo_side, hi_side = side * DETAIL_SIDE[0] / DETAIL_SIDE[1], side
    ids = np.unique(np.asarray(names, dtype=str), return_inverse=True)[1]
    small = np.nonzero(sizes <= hi_side)[0]
    if plain is not None:
        other = small[~np.asarray(plain, bool)[small]]
        small = other if len(other) else small
    if not len(small):                                   # one big part only: the middle of its box
        k = int(np.argmin(sizes))
        return [(1.0, centres[k], hi_side, [k])]
    cell = np.floor(centres[small] / hi_side).astype(np.int64)
    joints_at = np.asarray(joints_at, float).reshape(-1, 3)
    out = []
    _cells, inv = np.unique(cell, axis=0, return_inverse=True)
    inv = np.asarray(inv).reshape(-1)
    order = np.argsort(inv, kind="stable")
    for idx in np.split(small[order], np.nonzero(np.diff(inv[order]))[0] + 1):
        c = centres[idx].mean(axis=0)
        reach = np.abs(centres[idx] - c).max(axis=1) * 2.0 + sizes[idx]
        frame = _clip(float(np.percentile(reach, 80)), lo_side, hi_side)
        near = bool(len(joints_at)) and float(np.linalg.norm(joints_at - c, axis=1).min()) < frame
        score = math.sqrt(len(np.unique(ids[idx]))) * (1.8 if near else 1.0)
        idx = idx[np.argsort(-sizes[idx], kind="stable")][:12]
        out.append((score, c, frame, [int(i) for i in idx]))
    out.sort(key=lambda x: (-x[0], tuple(np.round(x[1], 6))))
    return out


def box(centre, side: float) -> np.ndarray:
    """The corners of a cube of ``side`` round ``centre``: what a detail shot frames."""
    h = side / 2.0
    return np.array([[centre[0] + x, centre[1] + y, centre[2] + z] for x in (-h, h) for y in (-h, h)
                     for z in (-h, h)])


# ------------------------------------------------------------------------------------------------ the light row
def light_settings(shot: Shot) -> dict:
    """The scene's Fresing settings the shot's light and background stand for ({}: nothing proposed)."""
    if shot.place == OWN:
        return {}
    if shot.place in STUDIO_PLACES or shot.place in env.INDOOR_KINDS and shot.place not in env.SKY_LIT:
        out = {"background": shot.place, "lighting": shot.light, "light_strength": 1.0, "exposure": 0.0,
               "light_rotation": studio.rotation_for(shot.light, shot.key_az)}
        if shot.place in STUDIO_PLACES:
            out["floor"] = "SHADOW"
        if shot.background:
            out["background_color"] = tuple(ral.srgb_to_linear(c) for c in ral.hex_to_rgb(shot.background))
        return out
    out = studio.look_settings(shot.light, shot.place, env.SEA_KINDS)
    out["background"] = shot.place
    if shot.light == "SUN":
        out.update(sun_elevation=shot.key_el, light_rotation=studio.rotation_for("SKY", shot.key_az))
    return out


def shot_words(shot: Shot) -> str:
    """The camera in one line: "From the front right, camera low, 42 mm"."""
    if shot.kind == "detail":
        return f"Close up from the {studio.side_words(shot.azimuth)}, a little from above, {shot.lens} mm"
    h = shot.height_share
    where = "low" if h < 0.5 else "near its top" if h <= 1.0 else "above its top"
    return f"From the {studio.side_words(shot.azimuth)}, camera {where}, {shot.lens} mm"


def light_words(shot: Shot) -> str:
    """The light and background in one line ('' when nothing is proposed)."""
    if shot.place == OWN:
        return ""
    side = studio.side_words(shot.key_az)
    if shot.light in SKY_LOOKS:
        light = "overcast" if shot.light == "OVERCAST" else f"low sun from the {side}"
    else:
        light = f"{ {i[0]: i[1] for i in studio.LIGHT_ITEMS}[shot.light].lower()} light from the {side}"
    if shot.place == "COLOR":
        ground = "dark" if _hsv(shot.background)[2] < 0.5 else "light"
        return f"{light[0].upper() + light[1:]}, {ground} background"
    if shot.place == "TRANSPARENT":
        return light[0].upper() + light[1:]
    return f"{env.KIND[shot.place].label}, {light}"


# ------------------------------------------------------------------------------------------------ pacing (A1–A5)
HOLD_BEFORE, HOLD_AFTER, OVERLAP = 1.0, 1.2, 0.15          # A1, A3


def motion_seconds(far_end_travel_m: float, part_size_m: float) -> float:
    """A2: how long a motion takes on film – far end at most 0.6 m/s (0.25 for a part under 1 m), at least 1.5 s."""
    v = 0.6 if part_size_m >= 1.0 else 0.25
    return round(max(1.5, min(10.0, far_end_travel_m / v * 1.6)), 1)     # 1.6: a smooth start and stop


SHORTEST = 1.5                   # A5: no shot of a film is shorter (s)


def cuts(moves, length: float, has=KINDS) -> list:
    """Task 0852e, "Use these in the film": [(s, kind)] – the whole machine first, close while the close thing moves,
    from the side for what comes after (nothing after: for a movement of the way there). ``moves``: (start, end, is it
    the close thing) in s; ``has``: the kinds of shots there are. No shot is shorter than ``SHORTEST``."""
    wide = [k for k in ("hero", "other") if k in has]
    if not wide:
        return [(0.0, "detail")] if "detail" in has else []
    out = [(0.0, wide[0])]
    after = wide[-1]
    near: list = []
    for a, b, close in sorted(moves):
        if close and "detail" in has:
            if near and a - near[-1][1] < SHORTEST:
                near[-1][1] = max(near[-1][1], b)
            else:
                near.append([a, b])
    for a, b in near:
        a, b = max(a, out[-1][0] + SHORTEST), min(b, length)
        if b - a < SHORTEST:
            continue
        out.append((a, "detail"))
        if length - b >= SHORTEST:
            out.append((b, after))
    if len(wide) == 2 and not any(k == "other" for _t, k in out):
        end = out[1][0] if len(out) > 1 else length
        starts = [a for a, _b, _c in sorted(moves) if SHORTEST <= a <= end - SHORTEST]
        at = starts[0] if starts else end / 2.0
        if end - at >= SHORTEST and at >= SHORTEST:
            out.insert(1, (at, "other"))
    return [(round(t, 2), k) for t, k in out]


def orbit_seconds(angle_deg: float, slow: bool = False) -> float:
    """A4: an orbit at most 8° a second (6° for a slow one), at least 4 s (A5)."""
    return round(max(4.0, abs(angle_deg) / (6.0 if slow else 8.0)), 1)
