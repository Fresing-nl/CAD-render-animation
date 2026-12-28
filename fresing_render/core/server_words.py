"""What the app says about the render server (task 0878b) – no Blender, nothing that reaches the network.

``hello_lines``: the answer to "Test the connection" in words. ``goes_line``: what goes there before a start. ``sending``:
MB of MB out of a job's line. ``frames_by_card`` / ``cards_line``: which card made how many frames, read from the server's
own log of a run (``GET /runs/<id>/log``, server/receiver.py: each card's last 20 kB). ``is_refusal``: a job the server did
not take."""

from __future__ import annotations

import re

from .words import plural

KEEP_DAYS = 7                                    # the server's own rule (server/receiver.py --keep-days)
ON_PC = "Render it on this PC"
OLD_COPY = ("Made before the render server was set up: open its project and add the job again, or start the queue there – "
            "then it can go to the server")
NO_SLEEP = "This PC does not sleep or shut down by itself after a render on the server"

_SENDING = re.compile(r"Sending the project to the server: (\d+) of (\d+) MB")
_LOG = re.compile(r"--- log_(\d+)\.txt")
_JOB = re.compile(r"\[([^\]\s]+)\] \d+% ")
_FRAME = re.compile(r"frame (\d+): render ")


def size_words(n: float) -> str:
    """"340 MB", "1.2 GB", "less than 1 MB"."""
    if n < 1e6:
        return "less than 1 MB"
    return f"{n / 1e6:.0f} MB" if n < 1e9 else f"{n / 1e9:.1f} GB"


def hello_lines(said: dict, version: str, blender: str) -> tuple[bool, list[str]]:
    """(this PC can render there, the lines) from ``server_link.hello()``."""
    if said.get("error"):
        return False, [str(said["error"])]
    cards, free = said.get("cards"), said.get("free_gb")
    apps = said.get("apps") if isinstance(said.get("apps"), dict) else {}
    if not isinstance(cards, int):
        return False, ["What answers at this address is not a Fresing Render server"]
    first = f"It answers: {plural(cards, 'graphics card')}"
    if isinstance(free, (int, float)):
        first += f", {free:,.0f} GB free"
    if version in apps:
        if apps[version] == blender:
            return True, [first, f"It has your version of the app ({version})"]
        return False, [first, f"For version {version} it has Blender {apps[version]}, this PC has {blender}: it refuses "
                              "projects until both are the same"]
    has = ", ".join(sorted(map(str, apps))) or "none"
    return False, [first, f"It does not have your version of the app ({version}), only: {has}. It refuses projects until it "
                          "has the same"]


def goes_line(n: float | None, forget: bool) -> str:
    """Before a start: how much goes there and when it is deleted there. ``n`` None: not known yet."""
    much = f"Up to {size_words(n)} go to the server" if n is not None else "The project and its files go to the server"
    if forget:
        return f"{much}. All of it is deleted there when everything is back"
    return f"{much}. It is deleted there when everything is back, the rest after {KEEP_DAYS} days"


def sending(message: str) -> tuple[int, int] | None:
    m = _SENDING.search(message or "")
    return (int(m[1]), int(m[2])) if m else None


def is_refusal(message: str) -> bool:
    """A failed job's line that is the server's or the way there: this PC could render it."""
    low = (message or "").lower()
    return any(w in low for w in ("the server", "render server", ON_PC.lower()))


def frames_by_card(log: str) -> dict[str, dict[int, set[int]]]:
    """{job: {card (0, 1 …): {frame, …}}}. A frame's line names no job: it belongs to the job's line that follows it (the
    runner prints the frame, then its progress)."""
    out: dict[str, dict[int, set[int]]] = {}
    card, waiting = None, []
    for line in (log or "").splitlines():
        if m := _LOG.match(line):
            card, waiting = int(m[1]), []
        elif card is None:
            continue
        elif m := _FRAME.match(line):
            waiting.append(int(m[1]))
        elif (m := _JOB.match(line)) and waiting:
            out.setdefault(m[1], {}).setdefault(card, set()).update(waiting)
            waiting = []
    return out


def add_frames(seen: dict, new: dict) -> None:
    """``new`` into ``seen``. A frame made twice (thrown away, a card that fell) stays with the first card seen."""
    for jid, cards in new.items():
        have = seen.setdefault(jid, {})
        for card, frames in cards.items():
            have.setdefault(card, set()).update(f for f in frames
                                                if not any(f in fs for c, fs in have.items() if c != card))


def cards_line(cards: dict[int, set[int]] | None, there: int = 0) -> str:
    """"Card 1: 14 frames, card 2: 31 frames"; the log keeps only its end: "Of the last 45 frames – card 1: 14, …" when
    more frames (``there``) are done than were seen."""
    rows = [(c, len(f)) for c, f in sorted((cards or {}).items()) if f]
    if not rows:
        return "Frames per card: not known yet"
    total = sum(n for _c, n in rows)
    if there > total:
        text = ", ".join(f"card {c + 1}: {n}" for c, n in rows)
        return f"Of {plural(total, 'frame')} seen – {text}"
    text = ", ".join(f"card {c + 1}: {plural(n, 'frame')}" for c, n in rows)
    return text[0].upper() + text[1:]


_THERE = re.compile(r"Frame (\d+) of \d+ on the server")


def frames_there(message: str) -> int:
    m = _THERE.match(message or "")
    return int(m[1]) if m else 0
