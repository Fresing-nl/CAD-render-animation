"""How a picture's colours come out, and how bright a sunny place is (task 0855a, study 0676). No Blender.

* **The colour view.** Older projects go through Blender's AgX with "AgX - Medium High Contrast", which makes strong
  paint pale: CAD yellow #F9A800 came out #E0AD70. The new colours go through "Khronos PBR Neutral", made for product
  pictures: a paint in normal light comes out as itself. ``neutral`` is its formula (Khronos PBR Neutral Tone Mapper
  Specification, github.com/KhronosGroup/ToneMapping), the same as Blender's within 1 of 255; ``light_for`` goes back:
  the light that shows a wanted colour.
* **The sun's glare.** Under the app's own sun light paint is washed out at exposure 0. A new project's Exposure starts
  at ``GLARE`` there (``start_exposure``); Weather & time takes the same off as far as its sun shines (``sun_glare``).
"""

from __future__ import annotations

import numpy as np

AGX = ("AgX", "AgX - Medium High Contrast")
NEUTRAL = ("Khronos PBR Neutral", "None")

START, SPREAD = 0.76, 0.24                 # the highlights roll off from here (0.8 - 0.04)
FADE = 0.15                                # … and lose their colour this fast
SHEEN = 0.04                               # what a clear surface mirrors of a white room: taken off again
TOP = 0.985                                # white itself would ask for endless light

GLARE = -1.0                               # EV: as the look Outdoor sun has had since task 0017
OLDER = -99.0                              # ``exposure_auto`` of a project the app leaves alone
SUNNY = ("SKY", "SEA", "DECK", "QUAY")     # the backgrounds under the app's own sky


def view(true_colours: bool) -> tuple:
    """(view transform, look) of a project's pictures."""
    return NEUTRAL if true_colours else AGX


def encode(c) -> np.ndarray:
    c = np.clip(np.asarray(c, np.float64), 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1.0 / 2.4) - 0.055)


def decode(c) -> np.ndarray:
    c = np.clip(np.asarray(c, np.float64), 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def neutral(rgb, exposure: float = 1.0) -> np.ndarray:
    """Scene light (linear sRGB, times ``exposure``) -> what the screen shows, still linear, 0 … 1."""
    c = np.maximum(np.asarray(rgb, np.float64)[..., :3] * exposure, 0.0)
    low = c.min(axis=-1, keepdims=True)
    c = c - np.where(low < 2 * SHEEN, low - low * low / (4 * SHEEN), SHEEN)
    peak = c.max(axis=-1, keepdims=True)
    new = 1.0 - SPREAD * SPREAD / (np.maximum(peak, START) + SPREAD - START)
    grey = 1.0 - 1.0 / (FADE * (np.maximum(peak, START) - new) + 1.0)
    rolled = c * new / np.maximum(peak, 1e-9) * (1.0 - grey) + new * grey
    return np.clip(np.where(peak < START, c, rolled), 0.0, 1.0)


def light_for(srgb) -> np.ndarray:
    """The light (linear sRGB) a surface has to send so the picture shows ``srgb`` (0 … 1) – ``neutral`` backwards. A
    very bright strong colour the view cannot show comes as near as it can."""
    t = np.minimum(decode(srgb), TOP)
    new = t.max(axis=-1, keepdims=True)
    peak = SPREAD * SPREAD / (1.0 - np.maximum(new, START)) + START - SPREAD
    grey = 1.0 - 1.0 / (FADE * (peak - np.maximum(new, START)) + 1.0)
    c = np.where(new <= START, t, np.maximum(t - new * grey, 0.0) / (1.0 - grey) * peak / np.maximum(new, 1e-9))
    low = c.min(axis=-1, keepdims=True)
    return c + np.where(low < SHEEN, 2.0 * np.sqrt(SHEEN * low) - low, SHEEN)


def start_exposure(background: str, sky_weather: str, timed: bool) -> float:
    """The Exposure a place starts with. ``timed``: Weather & time makes the sky (it takes the glare off itself)."""
    return GLARE if background in SUNNY and sky_weather == "SUN" and not timed else 0.0


def settle(exposure: float, auto: float, wanted: float) -> tuple:
    """(Exposure, ``exposure_auto``) after the place changed: the app moves only a value that is still its own."""
    if auto == OLDER or abs(exposure - auto) > 1e-6:
        return exposure, auto
    return wanted, wanted


def sun_glare(sun: float, sun_el: float) -> float:
    """EV Weather & time takes off for its sun (``sun`` 0 … 1: how far it shines; ``sun_el`` its height in degrees): all
    of it in daylight, nothing at sunset, where the light is weak by itself."""
    t = min(max((float(sun_el) - 2.0) / 18.0, 0.0), 1.0)
    return GLARE * min(max(float(sun), 0.0), 1.0) * t * t * (3.0 - 2.0 * t)
