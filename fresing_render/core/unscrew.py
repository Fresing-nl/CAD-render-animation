"""Screws and nuts unscrew along an exploded view's slider (task 0480j, the owner's pick J of study 0480), no Blender.

In a realistic take-apart a screw or nut does not just slide out: it **turns** out along its thread. A fastener piece
of an exploded view (the part library's fastener kinds, ``core/fasteners.py``) that moves along its own round axis turns
about that axis while it moves:

* **turns** = the length it is threaded over / its pitch – a bolt or screw: its length from the name (M12 x 40: 40 mm),
  else ``SHANK`` of its length along its axis (the head is not threaded); a fully threaded one (set screw, threaded
  rod, stud) its whole length; a nut: its own height. **Capped at** ``CAP`` turns, so a long bolt does not spin a
  hundred times.
* **pitch** = the one in the name (M12 x 1.5), else ISO 261's coarse pitch of its size (``COARSE``), else of the size
  nearest to the diameter measured from its round faces. A nut has the same pitch as its bolt (the same size).
* **right-hand** unless the name says left-hand (LH, Left hand, Linksgewinde, Linksdraad – a bare "links" / "left" is a
  place in a name, not a thread).
* **when**: evenly over its whole way out, in a realistic take-apart within its own part of the slider (its round's
  window). (Turning only while it travels its thread's length put all 8 turns of an M8x30 into ~3 frames of a 6 s step
  – more than half a turn a frame, which a video shows as a wheel turning backwards.)
* **which way**: unscrewing turns it anticlockwise seen from the end it leaves by – a positive turn about the direction
  it travels in (right-hand rule) for a right-hand thread, the other way for a left-hand one.
* Washers, pins, rivets, keys, a weld nut and a T-slot nut never turn; a fastener that moves across its axis (a radial
  explode) slides as before.

The angle is worked out from the share the piece stands at, never stored: 0 % is exactly the CAD place, 100 % the
view's place turned by the whole angle.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np

from . import fasteners

CAP = 8.0                    # turns shown at most (a long bolt does not spin a hundred times)
SHANK = 0.75                 # a bolt with no length in its name: this share of its length along its axis is threaded
ALONG = math.cos(math.radians(10.0))     # a move within 10° of the axis counts as "along its axis"
SNAP = 1e-5                  # a share this close to 1 is the end of the way (the slider keeps 32-bit numbers)
STEPS_PER_TURN = 8           # keys per turn where a turn is keyed (an animation step, the web page's clip)

# ISO 261 coarse pitches (mm) by nominal size (mm)
COARSE = {1.0: 0.25, 1.2: 0.25, 1.4: 0.3, 1.6: 0.35, 2.0: 0.4, 2.5: 0.45, 3.0: 0.5, 3.5: 0.6, 4.0: 0.7, 5.0: 0.8,
          6.0: 1.0, 7.0: 1.0, 8.0: 1.25, 10.0: 1.5, 12.0: 1.75, 14.0: 2.0, 16.0: 2.0, 18.0: 2.5, 20.0: 2.5,
          22.0: 2.5, 24.0: 3.0, 27.0: 3.0, 30.0: 3.5, 33.0: 3.5, 36.0: 4.0, 39.0: 4.0, 42.0: 4.5, 45.0: 4.5,
          48.0: 5.0, 52.0: 5.0, 56.0: 5.5, 60.0: 5.5, 64.0: 6.0}
FULL_THREAD = ("set_screw", "threaded_rod", "stud")
NO_TURN = ("weld_nut", "t_slot_nut")

_FINE_RE = re.compile(r"(?<![A-Z0-9])M\s?(\d{1,2}(?:[.,]\d)?)\s*[X×*]\s*(\d(?:[.,]\d{1,2})?)(?![\d.,])")
_LEFT_RE = re.compile(r"(?<![A-Z0-9])(LH|L\.H\.|LEFT[- ]?HAND(?:ED)?|LINKSGEWINDE|LINKSDRAAD|LINKS[- ]GEWINDE)"
                      r"(?![A-Z0-9])")


@dataclass(frozen=True)
class Thread:
    """A fastener's thread as the slider turns it: ``pitch`` and ``length`` (m) it is threaded over, ``turns`` shown
    (capped), ``left`` = a left-hand thread, ``kind`` = its fastener kind."""
    pitch: float
    length: float
    turns: float
    left: bool = False
    kind: str = ""
    nut: bool = False            # task 0696: a nut (the window's words count screws and nuts apart)

    @property
    def capped(self) -> bool:
        return self.length / self.pitch > CAP + 1e-9


def coarse(diameter_mm: float) -> float | None:
    """ISO 261's coarse pitch (mm) of the size nearest to ``diameter_mm`` (within 15 %), else None."""
    if not diameter_mm or diameter_mm <= 0:
        return None
    d = min(COARSE, key=lambda k: abs(k - diameter_mm))
    return COARSE[d] if abs(d - diameter_mm) <= 0.15 * d else None


def pitch_mm(name: str, diameter_mm: float | None = None) -> float | None:
    """A fastener's pitch (mm): the one in its name (M12 x 1.5), else the coarse pitch of the size in its name, else of
    the size nearest to its measured diameter, else None."""
    s = fasteners._normalise(name or "")
    m = _FINE_RE.search(s)
    if m:
        d = float(m.group(1).replace(",", "."))
        p = float(m.group(2).replace(",", "."))
        c = coarse(d)
        if 0 < p and (c is None or p <= c + 1e-9) and p < 0.35 * d:
            return p
    info = fasteners.parse(name or "")
    if info is not None and info.size:
        try:
            p = coarse(float(info.size[1:]))
        except ValueError:
            p = None
        if p is not None:
            return p
    return coarse(diameter_mm) if diameter_mm else None


def is_left(name: str) -> bool:
    """Does the name say a left-hand thread?"""
    return bool(_LEFT_RE.search(fasteners._normalise(name or "")))


def thread_of(name: str, extent: float, diameter: float | None = None) -> Thread | None:
    """The thread of the fastener called ``name``: ``extent`` = its length along its own axis (m), ``diameter`` = its
    thread's diameter measured from its round faces (m) or None. None when it does not turn (not a screw or nut, a
    washer, a pin, a weld nut …, or no pitch can be found)."""
    info = fasteners.parse(name or "")
    if info is None or info.family not in ("screw", "nut") or info.kind in NO_TURN:
        return None
    p = pitch_mm(name, diameter * 1000.0 if diameter else None)
    if p is None or extent <= 0:
        return None
    pitch = p / 1000.0
    if info.family == "nut" or info.kind in FULL_THREAD:
        length = extent
    elif info.length:
        length = min(float(info.length) / 1000.0, extent)
    else:
        length = SHANK * extent
    if length <= 0:
        return None
    return Thread(pitch, length, min(length / pitch, CAP), is_left(name), info.kind, info.family == "nut")


def along(offset, axis_dir) -> int:
    """+1 / -1 when a move ``offset`` runs along the axis direction (within 10°), 0 when it does not (or is nil)."""
    o = np.asarray(offset, float)
    d = np.asarray(axis_dir, float)
    no, nd = float(np.linalg.norm(o)), float(np.linalg.norm(d))
    if no < 1e-9 or nd < 1e-12:
        return 0
    c = float(o @ d) / (no * nd)
    return 1 if c >= ALONG else (-1 if c <= -ALONG else 0)


def angle(thread: Thread, share: float) -> float:
    """The turn (radians, about the direction it travels in) at ``share`` (0 … 1) of its own way: positive for a
    right-hand thread (unscrewing = anticlockwise seen from the end it leaves by)."""
    s = min(1.0, max(0.0, float(share)))
    if s > 1.0 - SNAP:                       # the slider's end read back as 0.9999998 (32 bits): the whole turn
        s = 1.0
    a = 2.0 * math.pi * math.fmod(thread.turns * s, 1.0)
    return -a if thread.left else a


def spin(point, direction, theta: float) -> np.ndarray:
    """4 x 4: a turn by ``theta`` (radians, right-hand) about the line through ``point`` along ``direction``."""
    d = np.asarray(direction, float)
    d = d / (np.linalg.norm(d) or 1.0)
    p = np.asarray(point, float)
    k = np.array([[0.0, -d[2], d[1]], [d[2], 0.0, -d[0]], [-d[1], d[0], 0.0]])
    r = np.eye(3) + math.sin(theta) * k + (1.0 - math.cos(theta)) * (k @ k)
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = p - r @ p
    return m


def key_shares(window, thread: Thread, a: float = 0.0, z: float = 1.0) -> list:
    """The slider shares (between ``a`` and ``z``) where a turning piece needs a key: ``STEPS_PER_TURN`` per turn over
    its window (so a key-to-key turn is never half a turn – a quaternion would then take the short way back)."""
    w0, w1 = (0.0, 1.0) if window is None else (float(window[0]), float(window[1]))
    n = max(1, int(math.ceil(thread.turns * STEPS_PER_TURN)))
    lo, hi = min(a, z), max(a, z)
    out = []
    for i in range(n + 1):
        s = w0 + (w1 - w0) * i / n
        if lo - 1e-12 <= s <= hi + 1e-12:
            out.append(round(s, 9))
    return out


def words(n: int, capped: int, nuts: int | None = None) -> str:
    """The window's row: what turns – ``n`` fasteners, ``nuts`` of them nuts (task 0696, review 0667 anim #18: two
    nuts read "2 screws and nuts turn out"; None = not known)."""
    from .words import plural
    if n <= 0:
        return "no screw or nut leaves along its thread"
    if nuts is None:
        s = f"{n} screws and nuts turn out" if n != 1 else "1 screw or nut turns out"
    else:
        nuts = max(0, min(int(nuts), n))
        parts = [plural(k, w) for k, w in ((n - nuts, "screw"), (nuts, "nut")) if k]
        s = " and ".join(parts) + (" turns out" if n == 1 else " turn out")
    if capped:
        s += f" (at most {CAP:.0f} turns shown)"
    return s
