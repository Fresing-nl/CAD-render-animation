"""A still's words while and after it renders (task 0444) – no Blender here.

Blender hands every render's state to the ``render_stats`` handler as one line, e.g.
``"Remaining: 01:58:59.28 | Mem: 366M | Sample 2/2048"``; the last line of a render that ran to its end is
``"… | Finished"``, of one stopped with Esc or the ✕ in the status bar ``"… | Cancelled"`` (measured in Blender 5.2.3 with
real X events: the ✕ ends the render with ``render_complete``, not ``render_cancel`` – so this line is how the app tells a
stopped picture from a finished one). ``read`` turns such a line into numbers, ``left_words`` into "about 6 min left".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_REMAINING = re.compile(r"Remaining:\s*(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)")
_SAMPLE = re.compile(r"Sample\s+(\d+)\s*/\s*(\d+)")


@dataclass
class Stats:
    remaining: float | None = None     # seconds, Blender's own estimate (None: not known yet)
    sample: int = 0
    samples: int = 0
    finished: bool = False
    cancelled: bool = False


def read(line: str) -> Stats:
    """One ``render_stats`` line as numbers."""
    st = Stats()
    text = line or ""
    m = _REMAINING.search(text)
    if m:
        h = int(m.group(1) or 0)
        st.remaining = h * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    m = _SAMPLE.search(text)
    if m:
        st.sample, st.samples = int(m.group(1)), int(m.group(2))
    parts = [p.strip() for p in text.split("|")]
    st.finished = "Finished" in parts
    st.cancelled = "Cancelled" in parts
    return st


def left_words(seconds: float | None) -> str:
    """"about 6 min left" – rounded the way a person says it; '' while not known."""
    if seconds is None or seconds < 0:
        return ""
    if seconds < 50:
        return "less than a minute left"
    minutes = int(round(seconds / 60.0))
    if minutes < 60:
        return f"about {max(1, minutes)} min left"
    h, m = divmod(minutes, 60)
    m = int(round(m / 5.0)) * 5                  # an hour or more: to 5 minutes
    if m == 60:
        h, m = h + 1, 0
    return f"about {h} h left" if m == 0 else f"about {h} h {m} min left"


def duration_words(seconds: float) -> str:
    """"about 6 min" / "about 1 h 20 min" / "under a minute" – for a time before a render starts."""
    words = left_words(seconds)
    if words == "less than a minute left":
        return "under a minute"
    return words[:-len(" left")] if words else ""


def running_words(device: str, st: Stats | None) -> str:
    """The status line while a still renders: "Rendering on CPU – about 6 min left (sample 3 of 512). Esc over the picture, or ✕, stops it"."""
    where = f"Rendering on {device}" if device else "Rendering"
    left = left_words(st.remaining) if st is not None else ""
    text = where + (" – " + left if left else " – working out the time left")
    if st is not None and st.samples and st.sample:
        text += f" (sample {st.sample} of {st.samples})"
    return text + ". Esc over the picture, or ✕, stops it"


def size_words(width: int, height: int, pct: int, quality_name: str) -> str:
    """The Picture's size line (task 0444, B2 row 13): the line names what is SAVED. ``pct`` = the quality's share of
    the size in % (Draft renders at 50 %): "960 × 540 px – Draft saves half: 480 × 270"."""
    mp = width * height / 1e6
    if pct >= 100:
        return f"{width} × {height} px  ({mp:.1f} MP)"
    w, h = width * pct // 100, height * pct // 100
    share = "half" if pct == 50 else f"{pct} %"
    return f"{width} × {height} px – {quality_name} saves {share}: {w} × {h}"


def speed_of(start: float, first: tuple | None, last: tuple | None, width: int, height: int) -> dict | None:
    """How fast this PC rendered (a finished still): ``first`` / ``last`` = (time, sample) of the first and the last
    sample seen, ``start`` = when the render started. Returns {"rate": s per sample and MP, "setup": s before the first
    sample} – the setup (reading the scene, loading the denoiser) does not grow with the picture's size."""
    mp = width * height / 1e6
    if not first or not last or mp <= 0 or last[1] <= first[1] or last[0] <= first[0]:
        return None
    return {"rate": (last[0] - first[0]) / ((last[1] - first[1]) * mp), "setup": max(0.0, first[0] - start)}


def expected_seconds(speed: dict | None, samples: int, width: int, height: int) -> float | None:
    """The time a picture should take at ``speed`` (``speed_of`` of an earlier render on this PC). Adaptive sampling
    often stops earlier, so this is about the longest it should take."""
    if not speed or not speed.get("rate"):
        return None
    return speed.get("setup", 0.0) + speed["rate"] * samples * width * height / 1e6


def plan_words(quality_name: str, width: int, height: int, seconds: float | None) -> str:
    """Make > Picture's line before it starts (row 2): "Final, 1920 × 1080 – about 6 min" (or "– the time shows once it
    starts" when this PC has not rendered a picture yet)."""
    base = f"{quality_name}, {width} × {height}"
    if seconds is None:
        return base + " – the time left shows once it starts"
    return base + " – " + (duration_words(seconds) or "under a minute") + " (from your last picture)"


def saved_words(path: str, pictures: str, project_saved: bool, sep: str = "\\") -> str:
    """What the status line says after a picture was saved (row 12). A project not saved yet saves into the Pictures
    folder: "Saved to Pictures\\Fresing Render (the project is not saved yet): <name>"; otherwise "Saved <path>"."""
    import os
    folder, name = os.path.split(path)
    if not project_saved and pictures:
        try:
            rel = os.path.relpath(folder, pictures)
        except ValueError:                       # another drive on Windows
            rel = ""
        if rel and not rel.startswith(".."):
            where = "Pictures" if rel == "." else "Pictures" + sep + rel.replace(os.sep, sep).replace("/", sep)
            return f"Saved to {where} (the project is not saved yet): {name}"
    return f"Saved {path}"
