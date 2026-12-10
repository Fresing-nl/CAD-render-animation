"""Task 0596: shots an experienced person would make, as the APP'S OWN RULES – and original per project.

No Blender here. The rules are written in plain words from general practice of product photography and machine
films (no one's work copied, no named style); each rule is a range, not a number. A project's own choices inside those
ranges come from a seed made of the project (its name + its model's part names), so the same project always gets the
same three proposals and two projects get different ones. The user's "more like this" / "less like that" moves the
middle of the ranges (``Taste``), never past a rule's edge.

Units: metres, degrees. Azimuth as the app's light (``core.studio.side_words``): 0 = right (+X), 90 = back (+Y),
180 = left, 270 = front (-Y).

The rules (``RULES`` – each proposal says which it used):
  S1 three-quarter    The hero shot looks at a corner, 25–45° off the front: two sides read, the shape has depth.
                      Straight front / side only for a technical sheet.
  S2 eye height       Tall machines (a crane): the camera low, 0.1–0.4 of their height, looking a little up – they
                      look big. Long, low machines (a gantry, a conveyor): high, 0.7–1.4 of their height, to read the
                      layout. Compact ones: just above their top.
  S3 lens             35–50 mm for a big machine in its surroundings (the place shows), 50–85 mm in a studio (less
                      bending of straight edges), 85–135 mm for a detail.
  S4 key light        From the side the camera is NOT on, 35–70° round from the camera and 25–45° high: one side lit,
                      one in shade – the form reads. The sun, low (8–25°) for a warm outdoor shot.
  S5 paint and metal  Glossy paint and bright metal show what they reflect: never a black void round them – a soft
                      studio or a sky; big flat panels at an angle to the key light (no white hot spot over a panel).
  S6 background       Against the machine's own colour: a strong paint colour → a neutral, a little darker or lighter
                      than the paint; a dark machine → a lighter background; never the paint's own hue.
  S7 scale            A machine over ~4 m gets surroundings that fit its use (quay, deck, hall) or stays in a studio
                      with a floor; a small machine stays in a studio.
  S8 framing          The machine fills 70–85 % of the width; a little more room on the side it faces or moves to.
  S9 sharpness        Whole-machine shots sharp throughout; only a detail gets a little blur behind it.
  A1 holds            0.8–1.2 s still before the first motion, 1.0–1.5 s after the last.
  A2 speed            A motion as fast as the real machine would look on film: the far end of the moving part at
                      ≤ 0.6 m/s (≤ 0.25 m/s for parts under 1 m), smooth start and stop; never under 1.5 s.
  A3 one at a time    One motion at a time unless asked; the next starts as the last slows down (10–20 % overlap).
  A4 camera moves     Slow: an orbit ≤ 8° a second, smooth start and stop; never during a fast machine motion.
  A5 cut length       A still shot ≥ 2.5 s, a camera move 4–10 s.
"""
from __future__ import annotations

import colorsys
import hashlib
import math
import random
from dataclasses import dataclass, field

RULES = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9", "A1", "A2", "A3", "A4", "A5")

USES = ("lifting", "offshore", "factory", "cnc", "product")
# S7: the places a use may stand in (studio always allowed)
PLACES = {"lifting": ("QUAY", "SKY"), "offshore": ("DECK", "QUAY", "SEA"), "factory": ("FACTORY", "ASSEMBLY"),
          "cnc": ("CNC", "FACTORY"), "product": ()}


@dataclass
class Model:
    """What the rules need to know about a machine: its box, its use, its main paint colour, its project."""
    size: tuple[float, float, float]           # x, y, z in metres
    use: str = "product"
    paint: str = "#CBD0CC"                      # the colour with the most surface ('#RRGGBB')
    project: str = ""                           # project name + part names: the seed
    front_az: float = 270.0                     # where its front faces (azimuth)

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
    name: str
    azimuth: float               # where the camera stands (deg)
    height_share: float          # camera height as a share of the machine's height
    pitch: float                 # camera tilt (deg, + looks up)
    lens: float                  # mm (36 mm sensor)
    fill: float                  # share of the picture's width the machine fills
    light: str                   # PRODUCT | DARK | WHITE | STUDIO | SUN | OVERCAST
    key_az: float                # where the key light / sun comes from (deg)
    key_el: float
    place: str                   # COLOR | QUAY | DECK | SEA | FACTORY | CNC | ASSEMBLY | SKY
    background: str              # '#RRGGBB' for COLOR, '' otherwise
    blur: str                    # NONE | LITTLE
    rules: list = field(default_factory=list)
    why: str = ""

    def key(self):
        """The choices that make two shots look alike or not (for the variation measure)."""
        return (round(self.azimuth / 30) % 12, round(self.height_share * 4), round(self.lens / 20), self.light,
                self.place, self.background[:3])


# ------------------------------------------------------------------------------------------------ taste
@dataclass
class Taste:
    """The user's leaning, learned from "more like this" / "less like that": a shift of each range's middle in
    -1 … +1 of its width (low camera … high camera, wide … long lens, light … dark, studio … place) and the looks
    they like or not. Kept per user (never in the project)."""
    height: float = 0.0
    lens: float = 0.0
    dark: float = 0.0
    place: float = 0.0
    liked: dict = field(default_factory=dict)       # light look -> weight

    def more(self, shot: Shot, model: Model, k: float = 0.35):
        self._nudge(shot, model, +k)

    def less(self, shot: Shot, model: Model, k: float = 0.35):
        self._nudge(shot, model, -k)

    def _nudge(self, shot: Shot, model: Model, k: float):
        lo, hi = height_band(model)
        self.height = _clip(self.height + k * (2 * (shot.height_share - lo) / (hi - lo) - 1))
        llo, lhi = lens_band(model, shot.place)
        self.lens = _clip(self.lens + k * (2 * (shot.lens - llo) / max(1e-6, lhi - llo) - 1))
        self.dark = _clip(self.dark + k * (1 if shot.light == "DARK" else -0.5))
        self.place = _clip(self.place + k * (1 if shot.place != "COLOR" else -1))
        self.liked[shot.light] = self.liked.get(shot.light, 1.0) * (1.6 if k > 0 else 0.5)


def _clip(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))


# ------------------------------------------------------------------------------------------------ the ranges
def height_band(m: Model) -> tuple[float, float]:
    """S2: camera height as a share of the machine's height."""
    return {"tall": (0.1, 0.4), "long": (0.7, 1.4), "compact": (0.9, 1.25)}[m.shape]


def lens_band(m: Model, place: str) -> tuple[float, float]:
    """S3."""
    return (35.0, 50.0) if place != "COLOR" else (50.0, 85.0)


def _pick(rng: random.Random, lo: float, hi: float, lean: float = 0.0) -> float:
    """A value in [lo, hi]: a triangle round the middle, its peak moved by the taste's lean (-1 … +1)."""
    mode = lo + (hi - lo) * (0.5 + 0.45 * lean)
    return rng.triangular(lo, hi, mode)


def _hsv(hexv: str):
    r, g, b = (int(hexv[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    return colorsys.rgb_to_hsv(r, g, b)


def _hex(h, s, v) -> str:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0, min(1, s)), max(0, min(1, v)))
    return "#%02X%02X%02X" % (round(255 * r), round(255 * g), round(255 * b))


def background_for(paint: str, rng: random.Random, dark: float = 0.0) -> str:
    """S6: a neutral with only a hint of the paint's opposite hue, clearly lighter or darker than the paint."""
    h, s, v = _hsv(paint)
    tint_h = (h + 0.5) % 1.0                               # the opposite hue, used very faintly
    if v >= 0.5:                                           # a light paint: a darker ground (a taste for dark: darker)
        val = min(rng.uniform(0.16, 0.32) - 0.08 * max(0.0, dark), v - 0.3)
    else:                                                  # a dark paint: a lighter ground
        val = max(rng.uniform(0.70, 0.88), v + 0.3)
    return _hex(tint_h, rng.uniform(0.02, 0.08) if s > 0.25 else rng.uniform(0.0, 0.03), val)


def seed_of(model: Model) -> int:
    return int(hashlib.sha256(model.project.encode("utf-8")).hexdigest()[:12], 16)


# ------------------------------------------------------------------------------------------------ proposals
def propose(model: Model, taste: Taste | None = None, n: int = 3, round_: int = 0) -> list[Shot]:
    """Three shots that follow the rules, chosen for this project (and this round of "show me others")."""
    taste = taste or Taste()
    rng = random.Random(seed_of(model) * 7919 + round_)
    side = rng.choice((-1, 1))                              # S1: which corner this project prefers
    out: list[Shot] = []
    # the hero: a three-quarter view, in a place that fits the use or a studio
    places = PLACES.get(model.use, ())
    big = model.footprint > 4.0 or model.height > 4.0
    p_place = (0.65 if big else 0.25) + 0.3 * taste.place
    place = rng.choice(places) if places and rng.random() < p_place else "COLOR"
    looks = ["PRODUCT", "DARK", "STUDIO", "WHITE"] if place == "COLOR" else ["SUN", "OVERCAST"]
    weights = [taste.liked.get(x, 1.0) * (1.0 + (0.8 * taste.dark if x == "DARK" else 0.0)) for x in looks]
    out.append(_shot("Hero, three-quarter", model, rng, taste, side, place, rng.choices(looks, weights)[0]))
    # the second: the other corner, other height and light – a contrast to the hero
    place2 = "COLOR" if place != "COLOR" else (rng.choice(places) if places and big else "COLOR")
    looks2 = [x for x in (["PRODUCT", "DARK", "STUDIO", "WHITE"] if place2 == "COLOR" else ["SUN", "OVERCAST"])
              if x != out[0].light]
    out.append(_shot("Other side, other light", model, rng, taste, -side, place2,
                     rng.choices(looks2, [taste.liked.get(x, 1.0) for x in looks2])[0], height_flip=True))
    # the third: a detail where something happens (closer, longer lens, a little blur)
    if n >= 3:
        out.append(_shot("Detail", model, rng, taste, side, out[0].place, out[0].light, detail=True))
    return out[:n]


def _shot(name, m: Model, rng, taste: Taste, side: int, place: str, light: str, height_flip=False, detail=False):
    rules = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9"]
    off = rng.uniform(25.0, 45.0)
    az = (m.front_az + side * off) % 360.0
    lo, hi = height_band(m)
    lean = -taste.height if height_flip else taste.height
    hs = _pick(rng, lo, hi, lean)
    if height_flip:                                         # the contrast shot: the other half of the band
        mid = (lo + hi) / 2
        hs = mid + (mid - hs) * 0.9 if abs(hs - mid) > 0.05 else (lo if hs > mid else hi)
        hs = max(lo, min(hi, hs))
    llo, lhi = (85.0, 135.0) if detail else lens_band(m, place)
    lens = round(_pick(rng, llo, lhi, taste.lens))
    pitch = 4.0 if m.shape == "tall" and hs < 0.5 else -rng.uniform(4.0, 12.0)
    # S4: the key light from the other side, 35–70° round from the camera
    if light in ("SUN",):
        key_az = (az - side * rng.uniform(70.0, 120.0)) % 360.0       # the sun across, a little from behind
        key_el = rng.uniform(8.0, 25.0)
    else:
        key_az = (az - side * rng.uniform(35.0, 70.0)) % 360.0
        key_el = rng.uniform(25.0, 45.0)
    bg = background_for(m.paint, rng, taste.dark + (0.6 if light == "DARK" else 0.0)) if place == "COLOR" else ""
    fill = rng.uniform(0.70, 0.85)
    why = (f"{'Close in' if detail else 'Three-quarter view'} from the {_side(az)}, camera "
           f"{'low' if hs < 0.5 else 'high' if hs > 1.0 else 'at the top'} ({hs:.2f} × its height), {lens} mm; "
           f"light from the {_side(key_az)}, {key_el:.0f}° high; "
           + (f"background {bg} against its paint {m.paint}" if bg else f"in the {place.lower()}"))
    return Shot(name, az, round(hs, 3), round(pitch, 1), lens, round(fill, 2), light, round(key_az, 1),
                round(key_el, 1), place, bg, "LITTLE" if detail else "NONE", rules, why)


def _side(az: float) -> str:
    sides = ("right", "back right", "back", "back left", "left", "front left", "front", "front right")
    return sides[int(math.floor(((az % 360.0) + 22.5) / 45.0)) % 8]


def check(shot: Shot, m: Model) -> list[str]:
    """Which rules a shot breaks (empty = it follows them all)."""
    bad = []
    off = abs(((shot.azimuth - m.front_az + 180) % 360) - 180)
    if shot.name != "Detail" and not 20.0 <= off <= 50.0:
        bad.append(f"S1: {off:.0f}° off the front")
    lo, hi = height_band(m)
    if not lo - 1e-6 <= shot.height_share <= hi + 1e-6:
        bad.append("S2: height out of its band")
    llo, lhi = (85.0, 135.0) if shot.name == "Detail" else lens_band(m, shot.place)
    if not llo <= shot.lens <= lhi:
        bad.append("S3: lens")
    gap = abs(((shot.key_az - shot.azimuth + 180) % 360) - 180)
    if shot.light not in ("OVERCAST",) and not 30.0 <= gap <= 125.0:
        bad.append(f"S4: key {gap:.0f}° from the camera")
    if shot.place == "COLOR":
        ph, ps, pv = _hsv(m.paint)
        bh, bs, bv = _hsv(shot.background)
        if abs(pv - bv) < 0.25:
            bad.append("S6: background as light as the paint")
        if ps > 0.25 and bs > 0.15 and min(abs(ph - bh), 1 - abs(ph - bh)) < 0.08:
            bad.append("S6: background in the paint's own hue")
    return bad


# ------------------------------------------------------------------------------------------------ pacing
def motion_seconds(far_end_travel_m: float, part_size_m: float) -> float:
    """A2: how long a motion takes on film – far end ≤ 0.6 m/s (0.25 for a part under 1 m), never under 1.5 s."""
    v = 0.6 if part_size_m >= 1.0 else 0.25
    return round(max(1.5, min(10.0, far_end_travel_m / v * 1.6)), 1)     # 1.6: a smooth start and stop


def orbit_seconds(angle_deg: float, machine_size_m: float, slow: bool = False) -> float:
    """A4: an orbit at ≤ 8°/s (≤ 6°/s when asked for slow), within a camera move's 4–10 s (A5) when it can."""
    rate = 6.0 if slow else 8.0
    return round(max(4.0, angle_deg / rate), 1)


HOLD_BEFORE, HOLD_AFTER, OVERLAP = 1.0, 1.2, 0.15          # A1, A3
