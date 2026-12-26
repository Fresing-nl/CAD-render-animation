"""Quick look's words and pace (task 0852c), no Blender: how long the rest takes, when it is long enough to say so and
offer the quick way, and a small PNG writer for the pictures read back from the graphics card."""

from __future__ import annotations

import struct
import zlib

import numpy as np

LONG = 120.0                 # s: a Quick look that takes longer says so and offers the quick way
KNOWN_PICTURES = 3           # the first picture also starts the drawing (measured 3 - 4 s more): never counted
QUICKER = 0.7                # Solid is offered when it takes at most this share of the time

SOLID, MATERIAL = "SOLID", "MATERIAL"
LOOKS = {SOLID: "Solid", MATERIAL: "Material preview"}


def default_look(view: str, no_card: bool) -> str:
    """What Quick look draws when nobody picked: Solid without a graphics card (measured 8 times quicker), else as
    the 3D view looks. A Rendered view is a real render: Material preview stands in for it."""
    if no_card or view in ("SOLID", "WIREFRAME"):
        return SOLID
    return MATERIAL


class Pace:
    """Seconds per picture, all counted: moving the model, drawing, saving and the app's own redraw in between."""

    def __init__(self, total: int):
        self.total = max(1, int(total))
        self.done = 0
        self._t1 = 0.0
        self._now = 0.0

    def tick(self, now: float) -> None:
        """One more picture is there at ``now`` (s)."""
        self.done += 1
        if self.done == 1:
            self._t1 = now
        self._now = now

    def per_picture(self) -> float | None:
        if self.done < min(KNOWN_PICTURES, self.total) or self.done < 2:
            return None
        return (self._now - self._t1) / (self.done - 1)

    def left(self) -> float | None:
        p = self.per_picture()
        return None if p is None else p * (self.total - self.done)

    def whole(self) -> float | None:
        p = self.per_picture()
        return None if p is None else p * self.total


def time_words(seconds: float) -> str:
    """"about 40 s" / "about 2 min" / "about 1 h 10 min"."""
    if seconds < 57.5:
        return f"about {max(5, int(round(seconds / 5.0)) * 5)} s"
    minutes = max(1, int(round(seconds / 60.0)))
    if minutes < 60:
        return f"about {minutes} min"
    h, m = divmod(int(round(minutes / 5.0)) * 5, 60)
    return f"about {h} h" + (f" {m} min" if m else "")


def progress_words(done: int, total: int, left: float | None) -> str:
    """"Quick look 120 of 526, about 2 min left"."""
    return f"Quick look {done} of {total}" + ("" if left is None or done >= total else f", {time_words(left)} left")


def long_words(whole: float, look: str, solid: float | None, piece: bool) -> str:
    """Said when the whole takes longer than ``LONG``. ``solid``: what Solid would take from the start (None: it is
    Solid already, or Solid is not quicker)."""
    text = f"This takes {time_words(whole)} in {LOOKS[look]}. "
    if solid is not None:
        return text + f"Solid takes {time_words(solid)}: click Solid above to start again in that look."
    return text + ("Quicker: Cancel, then pick a shorter piece of the film." if piece else
                   "Quicker: Cancel, then tick Only a piece of the film.")


def png_bytes(pixels: np.ndarray) -> bytes:
    """An 8-bit RGBA picture (rows bottom to top) as an opaque RGB PNG; packed lightly, for speed."""
    rgb = np.ascontiguousarray(pixels[::-1, :, :3])
    h, w = rgb.shape[:2]
    raw = np.zeros((h, w * 3 + 1), np.uint8)             # each row starts with its filter: 0 = none
    raw[:, 1:] = rgb.reshape(h, w * 3)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw.tobytes(), 1)) + chunk(b"IEND", b""))
