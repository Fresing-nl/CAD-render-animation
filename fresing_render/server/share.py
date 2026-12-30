"""Several Blenders, one per graphics card, render ONE film into one folder (task 0878a). No Blender in here.

A frame is taken by making its claim file, which only one can. There is no order between the cards: a faster one simply
takes more. ``farm.py`` frees the claims of a Blender that died and counts which frame it was on (``deaths_<job>.json``):
such a frame goes last, and after ``TRIES`` times nobody takes it any more.

``queue._film`` uses it: ``look()`` round the look at the frames that are there, ``film()`` for the frames, ``last()``
for who makes the video."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import stat
import time

TRIES = 3
FALLS = 2          # a card whose Blender ended this often on one job (opening it, a picture, the video) leaves that job out


def direct(path: str) -> bool:
    """No link, junction or other reparse point anywhere along the way, including a dangling last name."""
    path = os.path.abspath(path)
    while True:
        try:
            st = os.lstat(path)
            if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                return False
        except FileNotFoundError:
            pass
        except OSError:
            return False
        parent = os.path.dirname(path)
        if parent == path:
            return True
        path = parent


def stamp(folder: str) -> str:
    path = os.path.join(folder, "fingerprint.txt")
    if not direct(path):
        return ""
    with open(path, "rb") as fh:
        data = fh.read().strip()
    return hashlib.sha256(data).hexdigest() if data else ""


def put_json(path: str, data) -> None:
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    os.replace(tmp, path)


def read_sure(path: str):
    """What the file says, None when there is none. OSError: it cannot be read now (that says nothing about what is in
    it); ValueError: it is damaged."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return None


def read_json(path: str, other=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return other


class Share:
    def __init__(self, folder: str, job_id: str, card: int):
        self.folder, self.job, self.card = folder, job_id, card
        self.mine: set = set()
        self.per = 0.0                               # s a frame took on this card
        self.made = 0                                # frames this Blender finished

    def _claim(self, what) -> str:
        return os.path.join(self.folder, f"{self.job}.{what}.claim")

    def taken(self, what) -> bool:
        return os.path.exists(self._claim(what))

    def fell(self) -> bool:
        """This card's Blender ended ``FALLS`` times on this job: the job is for the others, the card for the next job."""
        return read_json(os.path.join(self.folder, f"fell_{self.job}.json"), {}).get(str(self.card), 0) >= FALLS

    def done(self) -> bool:
        return os.path.exists(os.path.join(self.folder, f"done_{self.job}.json"))

    def take(self, what) -> bool:
        """Only one gets it. The whole job (a picture, a film's video) also never again once it is done."""
        whole = what in ("job", "video")
        if whole and self.fell() or not self._take(what):
            return False
        if whole and self.done():                    # made between the look and the claim: the PC may be fetching it
            self.give(what)
            return False
        return True

    def _take(self, what) -> bool:
        try:
            fd = os.open(self._claim(what), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        try:
            os.write(fd, str(self.card).encode())
        finally:
            os.close(fd)
        self.mine.add(what)
        return True

    def give(self, what) -> None:
        self.mine.discard(what)
        try:
            os.remove(self._claim(what))
        except OSError:
            pass

    def free(self) -> None:
        for what in list(self.mine):
            self.give(what)

    # -- the film -----------------------------------------------------------------------------------------------------

    def _frames(self) -> str:
        return os.path.join(self.folder, f"frames_{self.job}.json")

    def deaths(self) -> dict:
        return {int(k): v for k, v in read_json(os.path.join(self.folder, f"deaths_{self.job}.json"), {}).items()}

    @contextlib.contextmanager
    def look(self, folder: str, first: int, last: int, stop):
        """One card at a time looks at the frames that are there. Gives True to the first of this run: only it may throw
        frames of an older film away. ``stop()`` is asked while another one looks (it raises to give up)."""
        while not self.take("look"):
            stop()
            time.sleep(0.1)
        try:
            if not direct(folder) or any(not direct(os.path.join(folder, n)) for n in os.listdir(folder)):
                raise RuntimeError("The server kept the render because its picture folder contains a link")
            first_look = not os.path.exists(self._frames())
            yield first_look
            if first_look and os.path.exists(os.path.join(self.folder, f"offer_{self.job}")):
                self._ask_for_missing(folder, first, last, stop)
            put_json(self._frames(), {"folder": os.path.basename(folder), "first": first, "last": last})
        finally:
            self.give("look")

    def _ask_for_missing(self, folder, first, last, stop):
        """Only now do we know the actual film stamp and range. The PC may already be off. In that case
        we render as usual. Only this card promotes whole files from this request, under the look claim."""
        have = set(os.listdir(folder))
        missing = [n for n in range(first, last + 1) if f"frame_{n:04d}.png" not in have]
        if not missing:
            return
        token = os.urandom(12).hex()
        stage = os.path.join(self.folder, token)
        os.mkdir(stage)
        request = os.path.join(self.folder, f"want_{self.job}.json")
        put_json(request, {"token": token, "stamp": stamp(folder), "missing": missing, "folder": os.path.basename(folder)})
        try:
            until = time.monotonic() + 8
            while not os.path.exists(os.path.join(stage, "ready")):
                stop()
                if time.monotonic() >= until:
                    # Each incoming picture changes the directory's time.
                    if time.time() - os.stat(stage).st_mtime > 8:
                        break
                    until = time.monotonic() + 1
                time.sleep(0.1)
            for n in missing:
                name = f"frame_{n:04d}.png"
                src, dst = os.path.join(stage, name), os.path.join(folder, name)
                if os.path.isfile(src) and direct(src) and not os.path.lexists(dst):
                    os.rename(src, dst)
        finally:
            os.remove(request)

    def film(self, first: int, last: int, path_of):
        """The frames for this card, one by one, each taken before it is given and freed after; until none is left that is
        missing and free."""
        while True:
            deaths, some = self.deaths(), False
            free = [f for f in range(first, last + 1) if deaths.get(f, 0) < TRIES and not self.taken(f)
                    and not os.path.exists(path_of(f))]
            for f in sorted(free, key=lambda f: (deaths.get(f, 0), f)):
                if os.path.exists(path_of(f)) or not self.take(f):
                    continue
                try:
                    if not os.path.exists(path_of(f)):         # (finished between the look and the claim)
                        some = True
                        yield f
                        self.made += os.path.exists(path_of(f))
                finally:
                    self.give(f)
            if not some:
                return

    def last(self, first: int, last: int, path_of) -> bool:
        """Every frame is there and this card makes the video. False: another card still has frames, or the video.
        Raises when only frames are missing that stopped Blender again and again."""
        gone = [f for f in range(first, last + 1) if not os.path.exists(path_of(f))]
        if not gone:
            return self.take("video")
        deaths = self.deaths()
        bad = [f for f in gone if deaths.get(f, 0) >= TRIES]
        if len(bad) == len(gone):
            raise RuntimeError(f"Picture {bad[0]} stopped the server's Blender {deaths[bad[0]]} times"
                               + (f", and {len(bad) - 1} more like it" if len(bad) > 1 else "")
                               + ". The other pictures are kept")
        return False

    def over_for_others(self, out_dir: str) -> bool:
        """Every frame is there and another card makes the video: no need to open the project."""
        d = read_json(self._frames())
        return bool(d) and self.taken("video") and all(
            os.path.exists(os.path.join(out_dir, d["folder"], f"frame_{f:04d}.png"))
            for f in range(d["first"], d["last"] + 1))
