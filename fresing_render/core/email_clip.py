"""Short clip for e-mail (task 0514, user tests V5) – no Blender.

One button makes a 5-second video small enough to send: the model turning round, or the first 5 s of the user's own
film, with the brand kit's title card, end card and logo. The numbers and words live here (tested); the clip itself is
an ordinary animation "E-mail clip" made by ``blender/email_clip.py`` and rendered by the queue."""

from __future__ import annotations

NAME = "E-mail clip"
TAG = "fr_email"                 # on the clip's animation, camera and saved scene
SECONDS = 5.0                    # the clip's own picture time
TITLE_SECONDS = 1.5
END_SECONDS = 2.0
RESOLUTION = "preview"           # 960 x 540 (16:9)
SMALL = "mail"                   # task 0698 (0663 #7): 480 x 270, "Half size" when the clip takes long on a slow PC
KBPS = 3500                      # the video's fixed bit rate, kbit/s: the size can be said before it is made
LIMIT_MB = 10.0                  # what most mail servers take
OVERHEAD = 1.03                  # the MP4's own bookkeeping
TURN, FILM = "TURN", "FILM"
MODES = (TURN, FILM)
QUESTION = "Short clip for e-mail: what should it show?"
MODE_WORDS = {TURN: "Turn round the model", FILM: "Start of my film"}
MODE_HELP = {TURN: "The camera goes once round the model in 5 s, fitted so the whole model stays in the picture",
             FILM: "The first 5 s of the animation selected in 6 Animation, with its own steps"}


def total_seconds(title_on: bool = True, end_on: bool = True, seconds: float = SECONDS) -> float:
    """The whole clip: title card + the 5 s + end card."""
    return (TITLE_SECONDS if title_on else 0.0) + seconds + (END_SECONDS if end_on else 0.0)


def megabytes(total: float, kbps: int = KBPS) -> float:
    """The MP4's size for ``total`` seconds at the fixed bit rate (MB of 1,000,000 bytes)."""
    return max(0.0, total) * kbps * 1000.0 / 8.0 / 1e6 * OVERHEAD


def size_words(total: float, kbps: int = KBPS) -> str:
    """"about 3.9 MB – fits in an e-mail"."""
    mb = megabytes(total, kbps)
    tail = "fits in an e-mail" if mb <= LIMIT_MB else f"more than the {LIMIT_MB:.0f} MB most mail takes"
    return f"about {mb:.1f} MB – {tail}"


def piece(film_seconds: float, seconds: float = SECONDS) -> tuple[float, float] | None:
    """The From – to piece (s) of a film the clip takes: its first ``seconds``; None when the film is not longer."""
    if film_seconds <= seconds + 1e-6:
        return None
    return 0.0, seconds


def camera_moves(blocks, seconds: float = SECONDS) -> bool:
    """Does a camera step move the camera within the clip's first ``seconds``? ``blocks``: (kind, enabled, start)."""
    return any(kind == "CAMERA" and on and start < seconds for kind, on, start in blocks)
