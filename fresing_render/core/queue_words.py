"""What the render queue says about its jobs (task 0445) – no Blender here.

A job is a plain dict here: ``kind`` (STILL / ANIMATION / TEST), ``status`` (WAITING / RUNNING / DONE / FAILED /
STOPPED), ``progress`` (0–100), ``message`` (the runner's last line). The queue's rows, the words at the click
("Added to the queue – 2 waiting before it") and the box under the list are made from these functions; the Blender side
(``blender/queue.py``) only gathers the numbers.
"""

from __future__ import annotations

import re
import time

from .render_time import duration_words, left_words
from .words import plural

PENDING = ("WAITING", "RUNNING")      # a job the queue still renders (task 0852g: a stopped or failed one waits for
#                                       "Render again")
KIND_WORD = {"STILL": "picture", "ANIMATION": "video", "TEST": "time test", "INSTRUCTIONS": "instructions PDF"}

# the runner's frame line: "Frame 12 of 240 on GPU (4.1 s per frame, about 16 min left)" (queue.render_animation)
_LEFT = re.compile(r"about\s+(\d+(?:\.\d+)?)\s*(s|min|h)\s+left")


def left_from_message(message: str) -> float | None:
    """Seconds left that the runner wrote into its line, or None."""
    m = _LEFT.search(message or "")
    if not m:
        return None
    n = float(m.group(1))
    return n * {"s": 1.0, "min": 60.0, "h": 3600.0}[m.group(2)]


def left_from_rate(first: tuple[float, float] | None, now: tuple[float, float]) -> float | None:
    """Seconds left from how fast the progress went since it was first seen: ``first`` / ``now`` = (time, %).
    None until it has moved 2 % or more (a picture sits at 5 % while Cycles renders: no guess from that)."""
    if not first:
        return None
    (t0, p0), (t1, p1) = first, now
    if p1 - p0 < 2.0 or t1 <= t0 or p1 >= 100.0:
        return None
    return (t1 - t0) * (100.0 - p1) / (p1 - p0)


def kinds_words(kinds) -> str:
    """["STILL", "STILL", "ANIMATION"] -> "2 pictures and 1 video"."""
    counts: dict[str, int] = {}
    for k in kinds:
        w = KIND_WORD.get(k, "job")
        counts[w] = counts.get(w, 0) + 1
    parts = [plural(n, w) for w, n in counts.items()]
    if len(parts) > 1:
        return ", ".join(parts[:-1]) + " and " + parts[-1]
    return parts[0] if parts else ""


def facts(quality_name: str, size: tuple[int, int] | None) -> str:
    """"Draft · 480 × 270" – what a job renders (the size SAVED: Draft renders at half size)."""
    if not size:
        return quality_name
    return f"{quality_name} · {size[0]} × {size[1]}"


def short_facts(quality_name: str, size: tuple[int, int] | None) -> str:
    """"Draft 540p" – the row's short form (the box under the list has "Draft · 960 × 540")."""
    return f"{quality_name} {size[1]}p" if size else quality_name


# ---------------------------------------------------------------------------
# task 0852g: the first picture, the time a film takes, what Start queue leaves out
# ---------------------------------------------------------------------------

AGAIN = "Render again"
OPENING = "Opening project"
BUILDING = "Building the animation"
_PICTURE = re.compile(r"[Rr]endering picture (\d+)(?: of \d+)?(?:, (\d+) %)?")


def picture_line(n: int, of: int, part: float | None) -> str:
    """The runner's line while a film's picture renders: "Rendering picture 1 of 240, 40 %"; before its first sample
    "Rendering picture 1 of 240 – reading the model"."""
    base = f"Rendering picture {n} of {of}"
    return base + (" – reading the model" if part is None else f", {part * 100:.0f} %")


def picture_state(message: str, progress: float) -> str:
    """What a rendering job's row says before its first picture is done, instead of "0 %": "starting", "picture 1",
    "picture 1 · 40 %"; '' once pictures are done (or for a job that is one picture)."""
    text = message or ""
    if progress <= 0.0 and text.startswith((OPENING, BUILDING, "Waiting on the server")):
        return "starting"
    m = _PICTURE.match(text)
    if not m:
        return ""
    return f"picture {m.group(1)}" + (f" · {m.group(2)} %" if m.group(2) else "")


def stopped_words(kind: str = "") -> str:
    """A stopped job's line: Start queue leaves it out until the user says so."""
    return "Stopped – " + (f"{AGAIN} goes on where it stopped" if kind == "ANIMATION" else f"{AGAIN} renders it")


def left_out_words(stopped: int, failed: int) -> str:
    """"2 stopped jobs are left out" ('' when none)."""
    parts = [plural(n, f"{w} job") for n, w in ((stopped, "stopped"), (failed, "failed")) if n]
    if not parts:
        return ""
    return " and ".join(parts) + (" is" if stopped + failed == 1 else " are") + " left out"


def ready_words(now: float, seconds: float, without: int = 0, started: bool = True) -> str:
    """"Ready about 05:40" (another day: "Ready about 05:40 on Sunday" once it is more than 20 hours away);
    ``without``: jobs whose time is not known are not in it."""
    end = now + max(0.0, seconds)
    text = "Ready about " + time.strftime("%H:%M", time.localtime(end))
    if seconds > 20 * 3600:
        text += time.strftime(" on %A", time.localtime(end))
    if not started:
        text += " if started now"
    if without:
        text += f", without {plural(without, 'job')} whose time is not known"
    return text


def row_state(status: str, progress: float, left: float | None, place: int = 0, stopping: bool = False,
              message: str = "") -> str:
    """The right-hand words of a queue row: "23 % · 6 min left", "Waiting · 2nd", "Done". ``message``: the runner's
    line – before a film's first picture is done it says "picture 1 · 40 %" (task 0852g)."""
    if status == "RUNNING":
        if stopping:
            return f"{progress:.0f} % · stopping"
        first = picture_state(message, progress)
        if first:
            return first
        words = left_words(left)
        short = words.replace("about ", "").replace("less than a minute left", "< 1 min left").replace(" left", "")
        return f"{progress:.0f} %" + (f" · {short}" if short else "")
    if status == "WAITING" and place:
        return "next" if place == 1 else _nth(place)
    return {"WAITING": "Waiting", "DONE": "Done", "FAILED": "Failed", "STOPPED": "Stopped"}.get(status, status.title())


def _nth(n: int) -> str:
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def behind_words(ahead_kinds, running_left: float | None, running: bool, in_run: bool = True) -> str:
    """The line under a waiting job: what it waits for.
    ``ahead_kinds``: the kinds of the pending jobs before it (the one rendering first); ``running_left``: seconds left on
    the job rendering now (None: not known yet); ``running``: the queue runs; ``in_run``: the running queue took this
    job when it started (a job added later waits for the next Start)."""
    if running and not in_run:
        return ("It renders at the next Start queue (the running queue only renders the jobs it started with)")
    if not ahead_kinds:
        return "Next to render" if running else "Waiting – Start queue renders it"
    text = "Waiting behind " + kinds_words(ahead_kinds)
    if running and running_left is not None:
        text += f" – the one rendering now has {left_words(running_left).replace(' left', '')} left"
    elif not running:
        text += " – Start queue renders them in order"
    return text


def added_words(place: int, before: int, running: bool, in_run: bool, delay_clock: str = "") -> str:
    """The words at the click when a job was added (without starting it)."""
    text = "Added to 7 Render queue – " + ("nothing waiting before it" if not before
                                         else f"{plural(before, 'job')} before it")
    if running and not in_run:
        return text + ". The running queue renders only what it started with: Start queue again when it is done"
    if delay_clock:
        return text + f". It starts with the others at {delay_clock}"
    if not running:
        return text + ". Start queue there renders it"
    return text


def already_words(place: int, status: str, progress: float) -> str:
    """A second click on a job that is still in the queue."""
    if status == "RUNNING":
        return f"Already rendering ({progress:.0f} %) – place {place} in 7 Render queue. No second copy was added"
    return f"Already in the queue (place {place}) – no second copy was added. 7 Render queue shows it"


def running_words(left_jobs: int) -> str:
    """Start queue while the queue runs: no "Error"."""
    return f"The queue is running – {plural(left_jobs, 'job')} left"


def start_now_words(clock: str) -> str:
    return f"Starts the queue now; the start at {clock} is dropped" if clock else "Starts the queue now"

