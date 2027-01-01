"""What stands round the machine on the web 3D page (task 0852n), without Blender: the limits, the picture of a wide
ground, the ticks' estimates and the export's honest time.

* **Limits**: ``LIMIT_TRIANGLES`` and ``LIMIT_MB`` are what the surroundings may add to a page together; plants are left
  out from the far end first (``take``).
* **A wide ground's picture** (``sheet_uv``): one picture from straight above, fine at the machine and coarser with the
  distance, so 6 km of quay or country fit in one file.
* **An honest time** (``Times``): this PC's last exports as "how many times longer than worked out", per kind of work
  (light with its device, the rest); without one a range."""

from __future__ import annotations

import json
import math
import os

import numpy as np

TICKS = ("ground", "hall", "people")
LIMIT_TRIANGLES = 400_000          # what the surroundings may add: a plain laptop draws them at 30 pictures a second
LIMIT_MB = 20.0
PLANT_TRIANGLES = 220_000          # of them for plants (the nearest first)
SHEET_PX = 2048
SHEET_NEAR = 12.0                  # m: inside this the picture is as fine as it gets
WIDE_M = 120.0                     # a floor wider than this gets one picture instead of 20 cm tiles

# measured on the web machine (4 cores, test crane, 24 Dec 2026): what one triangle, one baked look and one ground's
# picture add to the page and to the export
TRI_BYTES = 13.0
LOOK_BYTES = 45_000
SHEET_BYTES = 450_000
TRI_SECONDS = 6.0e-5
LOOK_SECONDS = 0.9
SHEET_SECONDS = 8.0


def sheet_uv(xy: np.ndarray, centre, reach: float, near: float = SHEET_NEAR) -> np.ndarray:
    """Points seen from above -> places 0 … 1 in the ground's picture: the distance from ``centre`` is drawn as
    asinh(d / near), so a metre at the machine takes many times the pixels of a metre at the horizon."""
    d = np.asarray(xy, np.float64)[:, :2] - np.asarray(centre, np.float64)[:2]
    r = np.hypot(d[:, 0], d[:, 1])
    top = math.asinh(max(float(reach), near) / near)
    k = np.where(r > 1e-9, np.arcsinh(r / near) / np.maximum(r, 1e-9), 1.0 / near) / top
    return 0.5 + 0.498 * np.clip(d * k[:, None], -1.0, 1.0)


def take(distance: np.ndarray, triangles: np.ndarray, budget: int) -> np.ndarray:
    """Which of many things go along (True): the nearest first, until their triangles reach ``budget``."""
    order = np.argsort(np.asarray(distance), kind="stable")
    total = np.cumsum(np.asarray(triangles, np.int64)[order])
    out = np.zeros(len(order), bool)
    out[order[total <= int(budget)]] = True
    return out


def cost(triangles: int, looks: int, sheets: int = 0, size: int = 1024) -> dict:
    """{"bytes", "seconds"} a tick adds, estimated (``size`` = the export's Texture size)."""
    looks *= (size / 1024.0) ** 2
    return {"bytes": int(triangles * TRI_BYTES + looks * LOOK_BYTES + sheets * SHEET_BYTES),
            "seconds": triangles * TRI_SECONDS + looks * LOOK_SECONDS + sheets * SHEET_SECONDS}


# ---------------------------------------------------------------------------
# the time of an export
# ---------------------------------------------------------------------------

UNKNOWN = (1.0, 10.0)              # without an export on this PC: from as worked out to ten times that (one took eleven)
KINDS = ("light CPU", "light GPU", "rest")
LEAST = 0.5                        # s: a shorter piece of work says nothing about the PC


class Times:
    """How this PC's last export compared with what was worked out, kept in one small file."""

    def __init__(self, path: str = ""):
        self.path = path
        self.ratio: dict = {}
        try:
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
            for k in KINDS:
                v = d.get(k) if isinstance(d, dict) else None
                if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and 0.0 < v < 1e4:
                    self.ratio[k] = float(v)
        except (OSError, ValueError):
            pass

    def note(self, kind: str, worked_out: float, took: float) -> bool:
        """The last export's piece ``kind`` was worked out as ``worked_out`` s and took ``took`` s."""
        if kind not in KINDS or worked_out < 1e-3 or took < LEAST:
            return False
        self.ratio[kind] = float(np.clip(took / worked_out, 1e-3, 9e3))
        return True

    def save(self) -> None:
        tmp = self.path + ".new"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.ratio, fh)
            os.replace(tmp, self.path)
        except OSError:                # (a read-only settings folder: the next export says a range again)
            pass

    def span(self, work: dict) -> tuple[float, float, bool]:
        """(at least, at most, known) seconds of ``work`` = {kind: seconds worked out}. Known: every piece that counts
        was timed on this PC – then both are the same."""
        lo = hi = 0.0
        known = True
        total = sum(work.values()) or 1.0
        for kind, s in work.items():
            r = self.ratio.get(kind)
            if r is not None:
                lo += s * r
                hi += s * r
            else:
                lo += s * UNKNOWN[0]
                hi += s * UNKNOWN[1]
                known = known and s < 0.02 * total
        return lo, hi, known


def _short(s: float) -> tuple[float, str]:
    if s < 90:
        return max(5, round(s / 5) * 5), "s"
    if s < 5400:
        return max(1, round(s / 60)), "min"
    return round(s / 3600, 1), "h"


def adds_words(seconds: float) -> str:
    """'30 s', '2 min': what a tick adds."""
    a, unit = _short(seconds)
    return f"{a:g} {unit}"


def span_words(lo: float, hi: float, known: bool) -> str:
    """'about 14 min' for a time this PC has shown, '2 – 20 min' for one it has not."""
    a, ua = _short(lo)
    b, ub = _short(hi)
    if known or (a, ua) == (b, ub):
        return f"about {b:g} {ub}"
    return f"{a:g} – {b:g} {ub}" if ua == ub else f"{a:g} {ua} – {b:g} {ub}"
