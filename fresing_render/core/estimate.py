"""How long a picture or a video will take on this PC, said before it starts (task 0513, user tests V3), and the
piece of a film that is rendered (V2) – no Blender here.

The numbers come from a short measurement in the open project (``blender/estimate.py``): two small renders of the
camera's picture at the chosen quality – the first one reads the scene (``setup``), the second one, with the scene still
loaded, gives the time per sample and megapixel (``rate``) and what comes after the last sample (denoising, ``tail``).
A video adds the time the app needs to move to the next frame (``frame_work``: milling, chips, cables) and the time a
later frame needs before its first sample (``warm``). Cycles stops sampling a pixel early when it is clean (adaptive
sampling): ``ADAPTIVE`` is the share of the samples that is rendered on average, measured on the test crane.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

ASK_PICTURE = 10 * 60          # a picture over ~10 min asks Start / Make it smaller / Cancel first
ASK_VIDEO = 60 * 60            # a video (or a queue) over ~1 h asks first
QUIET = 60                     # under a minute: a Make says nothing extra
ADAPTIVE = 0.9                 # the share of the samples adaptive sampling renders: 0.9 measured (test crane, Draft, 4 cores)
START = 15.0                   # a queued job: Blender started in the background, the project opened, the steps built
SAMPLES_MEASURED = 16          # the measurement's samples (the time per sample does not depend on how many)


@dataclass
class Speed:
    """What one measurement found (seconds; ``rate`` and ``tail`` per megapixel)."""
    setup: float = 0.0          # the first render: reading the scene before its first sample
    warm: float = 0.0           # a later frame: before its first sample, the scene already loaded
    rate: float = 0.0           # s per sample and megapixel
    tail: float = 0.0           # s per megapixel after the last sample (denoising, the picture handed over)
    frame_work: float = 0.0     # s the app needs to move to another frame of the built animation
    eevee: bool = False         # EEVEE: ``rate`` is s per megapixel of a whole frame (no samples)

    def frame(self, samples: int, width: int, height: int) -> float:
        """One frame after the first: the scene stays loaded."""
        mp = max(1, width) * max(1, height) / 1e6
        if self.eevee:
            return self.warm + self.rate * mp
        return self.warm + (self.rate * samples * ADAPTIVE + self.tail) * mp

    def first(self, samples: int, width: int, height: int) -> float:
        return self.setup - self.warm + self.frame(samples, width, height)


def picture_seconds(sp: Speed, samples: int, width: int, height: int) -> float:
    return max(0.0, sp.first(samples, width, height))


def video_seconds(sp: Speed, samples: int, width: int, height: int, frames: int, queued: bool = True) -> float:
    """A video of ``frames`` frames: the first one reads the scene, every other one costs a frame change and its own
    render; ``queued``: it renders in the background queue (Blender starts and builds the steps first)."""
    n = max(1, int(frames))
    per = sp.frame(samples, width, height) + sp.frame_work
    return (START if queued else 0.0) + sp.first(samples, width, height) + (n - 1) * per


def words(seconds: float | None) -> str:
    """"about 14 min on this PC" / "under a minute on this PC" ('' when not known)."""
    if seconds is None:
        return ""
    if seconds < QUIET:
        return "under a minute on this PC"
    minutes = int(round(seconds / 60.0))
    if minutes < 60:
        return f"about {max(1, minutes)} min on this PC"
    h, m = divmod(minutes, 60)
    m = int(round(m / 5.0)) * 5
    if m == 60:
        h, m = h + 1, 0
    if h >= 10:                                  # ten hours and more: to the hour
        h = int(round(minutes / 60.0))
        m = 0
    return f"about {h} h on this PC" if m == 0 else f"about {h} h {m} min on this PC"


def short(seconds: float | None) -> str:
    """"14 min" / "2 h 30 min" / "under 1 min" – for the choices of the question."""
    w = words(seconds)
    if not w:
        return ""
    w = w.replace(" on this PC", "")
    return "under 1 min" if w == "under a minute" else w.replace("about ", "")


def asks(video: bool, seconds: float | None) -> bool:
    """True when a Make should ask Start / Make it smaller / Cancel first."""
    return seconds is not None and seconds > (ASK_VIDEO if video else ASK_PICTURE)


def says(seconds: float | None) -> bool:
    """True when a Make says its time when it starts (a quick one says nothing extra)."""
    return seconds is not None and seconds >= QUIET


# ---------------------------------------------------------------------------
# the piece of the film (V2): From – to in seconds
# ---------------------------------------------------------------------------

def total_frames(length: float, fps: int) -> int:
    """The film's frames, as ``animation.frame_of(a, length_seconds(a))``: frame f is at (f - 1) / fps s."""
    return 1 + int(round(max(0.0, length) * fps))


def piece_frames(start: float, end: float, fps: int, frames: int) -> tuple[int, int]:
    """(first, last) frame of the piece start – end s, inside 1 … ``frames``; 12.0 – 14.5 s at 24 fps = 60 frames.
    The end of the film keeps its last frame."""
    fps = max(1, int(fps))
    frames = max(1, int(frames))
    a, b = sorted((max(0.0, float(start)), max(0.0, float(end))))
    first = min(frames, 1 + _half_up(a * fps))
    last = _half_up(b * fps)
    if last >= frames - 1:                       # the film's end (frame N is at (N - 1) / fps)
        last = frames
    return first, max(first, min(frames, last))


def _half_up(x: float) -> int:
    """x rounded, a half always up (Python's round() takes a half to the even number: 12.5 -> 12, 13.5 -> 14)."""
    return int(math.floor(x + 0.5 + 1e-9))


def is_whole(first: int, last: int, frames: int) -> bool:
    return first <= 1 and last >= frames


def piece_words(start: float, end: float, fps: int, frames: int) -> str:
    """"Renders 12.0 – 14.5 s (60 frames)"."""
    first, last = piece_frames(start, end, fps, frames)
    n = last - first + 1
    a, b = piece_seconds(first, last, fps, frames)
    return f"Renders {a:.1f} – {b:.1f} s ({n} frame{'' if n == 1 else 's'})"


def piece_suffix(first: int, last: int, fps: int, frames: int) -> str:
    """The piece in a file name: "_12.0-14.5s" ('' for the whole film)."""
    if is_whole(first, last, frames):
        return ""
    a, b = piece_seconds(first, last, fps, frames)
    return f"_{a:.1f}-{b:.1f}s"


def piece_seconds(first: int, last: int, fps: int, frames: int) -> tuple[float, float]:
    """The piece's start and end in seconds (the end of the film = its length)."""
    fps = max(1, int(fps))
    return (first - 1) / fps, (last / fps) if last < frames else (frames - 1) / fps


def timeline_piece(frame_start: int, frame_end: int, fps: int, length: float) -> tuple[float, float]:
    """From – to in seconds from the timeline's Start / End (frames), inside the film."""
    fps = max(1, int(fps))
    a = max(0.0, (int(frame_start) - 1) / fps)
    b = min(max(0.0, length), max(0.0, int(frame_end) / fps))
    if b <= a:
        a, b = 0.0, max(0.0, length)
    return round(a, 2), round(b, 2)


# ---------------------------------------------------------------------------
# a Time test's words read back ("2.3 s per frame on CPU: about 5 min for 126 frames at 1920x1080")
# ---------------------------------------------------------------------------

_PER = re.compile(r"([\d.]+) s per frame")
_ONLY = re.compile(r"Time test: ([\d.]+) s for the only frame")


def per_frame_of_test(message: str) -> float | None:
    """The seconds per frame a finished Time test measured, or None."""
    m = _PER.search(message or "")
    if m:
        return float(m.group(1))
    m = _ONLY.search(message or "")
    return float(m.group(1)) if m else None


_FACTS = re.compile(r"for (\d+) frames at (\d+)x(\d+)")
_FACTS_TAIL = re.compile(r"about [^:]*? for \d+ frames at \d+x\d+")
LONG_TEST = 30 * 60              # task 0559: a Time test that says more than ~30 min offers Quick look / From – to
CHANGED = "Changed – test again"


def test_facts(message: str) -> tuple[int, int, int] | None:
    """(frames, width, height) a finished Time test's line names, or None (the one-frame line names no size)."""
    m = _FACTS.search(message or "")
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def test_total(message: str) -> float | None:
    """The whole film's seconds a finished Time test's line says (per frame x frames), or None."""
    per, facts = per_frame_of_test(message), test_facts(message)
    return per * facts[0] if per is not None and facts else None


def test_is_long(message: str) -> bool:
    total = test_total(message)
    return total is not None and total > LONG_TEST


def test_changed(test_quality: str, message: str, quality: str, width: int, height: int, frames: int,
                 film_frames: int | None = None, test_piece=(0, 0), piece=(0, 0)) -> bool:
    """Task 0559 (0550 row 28): the Time test was made with other settings than the video has now (quality, size,
    frames). A test line that names no size (one frame) is judged by its quality only. Task 0698 (0663 #7): a test
    of the whole film (``film_frames``) still holds when only From – to took a piece of it – its seconds per frame are
    the same (``test_line`` says the piece's time); a test of a piece holds only for that same piece."""
    if test_quality != quality:
        return True
    facts = test_facts(message)
    if facts is None:
        return False
    if facts[1:] != (width, height):
        return True
    if tuple(test_piece or (0, 0))[0]:
        return tuple(test_piece) != tuple(piece or (0, 0)) or facts[0] != frames
    if facts[0] == frames:
        return False
    return not (film_frames is not None and facts[0] == film_frames)


def duration_words(seconds: float) -> str:
    """"40 s" / "17 min" / "1.8 h" – as a Time test's line says it (the queue's own words)."""
    if seconds < 90:
        return f"{seconds:.0f} s"
    if seconds < 5400:
        return f"{seconds / 60:.0f} min"
    return f"{seconds / 3600:.1f} h"


def test_line(message: str, frames: int, cards: int = 0) -> str:
    """Task 0698 (0663 #7): a finished Time test's line for ``frames`` frames (a From – to piece of the film it
    tested): "130.0 s per frame on X: about 17 min for 8 frames at 960x540". The line as it is when it names no
    frames or the same number. ``cards``: title and end card frames of the film (they take no render time)."""
    facts, per = test_facts(message), per_frame_of_test(message)
    text = message or ""
    if facts is not None and per is not None and facts[0] != frames:
        text = _FACTS_TAIL.sub(f"about {duration_words(per * max(1, frames))} for {frames} frames at "
                               f"{facts[1]}x{facts[2]}", text)
    if cards and facts is not None:       # task 0851b: the film's frames, as the Video box says them
        text = text.replace(f"for {frames} frames at", f"for {frames + cards} frames ({frames} to render) at")
    return text


_ROUGH = re.compile(r"Rough: (.+?) for (\d+) frames?")


def rough_words(seconds: float, frames: int) -> str:
    """Task 0852g: the first guess of a Time test, from a tiny picture: "Rough: about 17 min for 126 frames"."""
    return f"Rough: about {duration_words(seconds)} for {frames} frames"


def rough_of_test(message: str) -> str:
    """"about 17 min" of a Time test that still renders ('' when it says no rough time)."""
    m = _ROUGH.search(message or "")
    return m.group(1) if m else ""


def test_progress(progress: float, left: float | None, message: str = "") -> str:
    """"frame 1 of 2 – 3 min left" while the Time test renders (its two frames: the first at 5 %, the next at 50 %).
    Task 0852g: with the rough time in front once the tiny picture gave one: "rough: about 17 min for the video. Exact
    time: frame 1 of 2 – 3 min left"."""
    text = f"frame {1 if progress < 50 else 2} of 2"
    rough = rough_of_test(message)
    if rough:
        text = f"rough: {rough} for the video. Exact time: {text}"
    s = short(left) if left is not None else ""
    return f"{text} – {s} left" if s else text


# ---------------------------------------------------------------------------
# "Make it smaller" (V3): the choices and each one's time
# ---------------------------------------------------------------------------

@dataclass
class Choice:
    key: str            # PIECE / DRAFT / HALF
    label: str          # "Only 12.0 – 14.5 s"
    seconds: float      # the new estimate


SMALLER_SIZE = {"8k": "4k", "4k": "hd", "qhd": "preview", "hd": "preview"}   # about half the width and height
EMAIL_SMALLER = {"preview": "mail"}   # task 0698 (0663 #7): only the e-mail clip goes on down to 480 x 270
SIZE_NAMES = {"mail": "270p", "preview": "540p", "hd": "1080p", "qhd": "1440p", "4k": "4K", "8k": "8K"}


def smaller(video: bool, seconds_of, quality: str, resolution: str, piece: tuple | None) -> list[Choice]:
    """The ways to make it smaller, each with its new estimate. ``seconds_of(quality=, resolution=, piece=)`` works the
    time out for a change; ``piece`` = (label, (first, last)) of a piece to offer, or None."""
    out = []
    if video and piece is not None:
        label, frames = piece
        out.append(Choice("PIECE", label, seconds_of(piece=frames)))
    if quality not in ("draft", "eevee"):
        out.append(Choice("DRAFT", "Draft", seconds_of(quality="draft")))
    half = SMALLER_SIZE.get(resolution)
    if half:
        out.append(Choice("HALF", f"Half size ({SIZE_NAMES.get(half, half)})", seconds_of(resolution=half)))
    return [c for c in out if c.seconds is not None and not math.isnan(c.seconds)]
