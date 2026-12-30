"""On the server: the runs, and one Blender per graphics card that works on them (task 0878a). No Blender in here.

    <root>/users/<user>/runs/<id>/   manifest.json · projects/ files/ cache/ (links into the user's store) · out/<job>/…
                                     fin/<job>/… (finished outputs for the customer folder) · claims/ (share.py) ·
                                     card_<n>.json log_<n>.txt tmp_<n>/ (each card's own) · stop stop_now stop_<job> over.json

A run is on the disk before the server says yes, so a server that was switched off goes on with it at its next start.
All cards work on the oldest run; a card with nothing left to do there goes on to the next. A card's Blender that dies,
or gives no sign of life for as long as it said it may (``card.py``: ``quiet``), is ended and started again; its frame is free
again at once. A card that gets nowhere three times in a row sits this run out, the others go on."""

from __future__ import annotations

import errno
import json
import os
import shutil
import signal
import stat
import subprocess
import tempfile
import threading
import time

if __package__:
    from . import parts as P
    from .share import FALLS, TRIES, direct, put_json, read_json, read_sure
    from .store import Missing, Store, link
else:
    import parts as P
    from share import FALLS, TRIES, direct, put_json, read_json, read_sure
    from store import Missing, Store, link

DAY = 24 * 3600.0
STOPPED = "Stopped"
CANNOT_READ = "The server cannot read its disk – it tries again"
AGAIN = "The server's Blender stopped again and again on this project"
NEWER = "This render was started again: the newer one took over"
AGAIN_S = float(os.environ.get("FRESING_SERVER_AGAIN") or 5.0)     # s until what could not be read or deleted is tried again
DROPPED, FORGET = "dropped", "forget"             # in a run's folder: it is to be deleted; its project's files too
STUCK_S = 60.0                                    # s the last cards may take to be ended before the run is given up


def write_json(path: str, data) -> None:
    """In one step and on the disk: a power cut leaves the old one or the new one."""
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except OSError:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _raise(exc):
    raise exc


def _checked_outputs(folder, sums, partial=False):
    """Names whose bytes still match the PC receipt. Recheck leftovers before retrying an interrupted deletion."""
    actual = set()
    for top in ("out", "fin"):
        root = os.path.join(folder, top)
        if not direct(root):
            return None
        if partial and not os.path.lexists(root):
            continue
        for d, dirs, names in os.walk(root, onerror=_raise):
            if any(not direct(os.path.join(d, name)) for name in dirs):
                return None
            dirs[:] = [n for n in dirs if n not in ("_labels", "_video")]
            for name in names:
                path = os.path.join(d, name)
                if not direct(path) or not os.path.isfile(path):
                    return None
                if name.endswith((".tmp.png", ".part.png")):
                    continue
                rel = os.path.relpath(path, folder).replace(os.sep, "/")
                if rel not in sums or P.file_sha(path) != sums[rel]:
                    return None
                actual.add(rel)
    return actual


def left_words(seconds: float) -> str:
    return f"about {seconds:.0f} s left" if seconds < 90 else f"about {seconds / 60:.0f} min left" if seconds < 5400 \
        else f"about {seconds / 3600:.1f} h left"


class Run:
    def __init__(self, folder: str, user: str, m: dict):
        self.dir, self.user, self.m = folder, user, m
        self.id = os.path.basename(folder)
        self.created = m.get("created", 0)
        self.epoch = os.urandom(6).hex()          # the list of files starts again when the server was started again
        self.files: list[dict] = []               # given out, in the order they were found: {"name", "size", "sha"}
        self.known: dict[str, tuple] = {}         # name -> (size, time) as it was given out
        self.idle: set[int] = set()               # cards that found nothing left to do
        self.failed: set[int] = set()             # of these: they could not do a job (too little memory?)
        self.out: set[int] = set()                # cards that got nowhere TRIES times in a row
        self.row: dict[int, int] = {}             # card -> how often in a row
        self.fell: dict[str, dict[int, int]] = {} # job -> card -> how often its Blender ended on it (share.py: ``fell``)
        self.again = False                        # a card's work came free since the others looked
        self.faults = 0                           # how often the server itself could not go on with it
        self.asleep = 0.0                         # its folder could not be made ready after a start: tried again then
        self.films: dict[str, dict] = {}         # range belonging to the list, including its earlier entries
        self.held: dict[str, list[str]] = {}      # job -> its files that are there but cannot be read now
        self.why = ""                             # why its Blender could not be started
        self.heard = 0.0                          # when a PC asked for it last
        self.lock = threading.RLock()
        self._over = read_json(self.path("over.json"))

    def path(self, *names) -> str:
        return os.path.join(self.dir, *names)

    def over(self) -> dict | None:
        return self._over

    def end(self, words: str = "") -> None:
        self._over = {"at": time.time(), "words": words}
        try:
            write_json(self.path("over.json"), self._over)
        except OSError as exc:                    # a full disk: it is over all the same
            print("a run's end could not be written:", exc.strerror, flush=True)

    def asked(self, what: str = "stop") -> bool:
        return os.path.exists(self.path(what))

    def cards(self) -> dict[int, dict]:
        out = {}
        for name in os.listdir(self.dir):
            if name.startswith("card_") and name.endswith(".json") and name[5:-5].isdigit():
                c = read_json(self.path(name))
                if isinstance(c, dict):
                    out[int(name[5:-5])] = c
        return out

    def settle(self, card: int) -> dict:
        """A card's Blender is gone: its claims are free, nothing of it is "running". Returns its last note, with the
        ``frames`` it was on and the ``jobs_on`` it held as a whole (opening the project, a picture, the video)."""
        claims, frames, on = self.path("claims"), [], set()
        for name in os.listdir(claims):
            if not name.endswith(".claim"):
                continue
            path = os.path.join(claims, name)
            for i in range(10):                   # (another card may be writing its number into it at this very moment)
                whose = read_json(path)
                if whose is not None:
                    break
                time.sleep(0.02)
            if whose is None or whose == card:
                try:
                    os.remove(path)
                except OSError:
                    pass
                jid, what, _ = name.rsplit(".", 2)
                if whose == card and what.isdigit():
                    frames.append((jid, what))
                elif whose == card and what in ("job", "video"):
                    on.add(jid)
        note = read_json(self.path(f"card_{card}.json"), {}) or {}
        jobs = note.get("jobs", {})
        on |= {j for j, r in jobs.items() if r.get("status") == "RUNNING"} - {j for j, _f in frames}
        note["jobs"] = {j: r for j, r in jobs.items() if r.get("status") != "RUNNING"}
        try:                                      # (what it made is counted once)
            put_json(self.path(f"card_{card}.json"), dict(note, made=0, pid=0))
        except OSError:                           # a full disk: then without its note
            try:
                os.remove(self.path(f"card_{card}.json"))
            except OSError:
                pass
        return dict(note, frames=frames, jobs_on=on)

    def died(self, card: int) -> None:
        """Its Blender died or hung: which frame it was on counts, and so does a card that gets nowhere."""
        note = self.settle(card)
        for jid, f in note["frames"]:
            path = self.path("claims", f"deaths_{jid}.json")
            d = read_json(path, {})
            d[f] = d.get(f, 0) + 1
            self._put(path, d)
        known = bool(note["jobs_on"])             # one job is to blame: this card leaves that one out, not the run
        for jid in note["jobs_on"]:
            d = self.fell.setdefault(jid, read_fell(self, jid))
            d[card] = d.get(card, 0) + 1
            known = known and d[card] <= FALLS    # (it took it all the same: its note could not be written?)
            self._put(self.path("claims", f"fell_{jid}.json"), d)
        if not known:
            self.nowhere(card, bool(note.get("made")))
        self.look_again()

    def look_again(self) -> None:
        """Something is free again. A card that is just ending may have looked before that: once more at the end, too."""
        self.idle &= self.failed
        self.again = True

    def undone(self) -> bool:
        return any(not os.path.exists(self.path("claims", f"done_{j['id']}.json")) and not self.asked("stop_" + j["id"])
                   for j in self.m["jobs"])

    def nowhere(self, card: int, made: bool = False) -> None:
        """A start of this card's Blender that brought nothing (``made``: a little)."""
        self.row[card] = 1 if made else self.row.get(card, 0) + 1
        if self.row[card] >= TRIES:
            self.out.add(card)

    @staticmethod
    def _put(path: str, data: dict) -> None:
        try:
            put_json(path, data)
        except OSError as exc:                    # a full disk: it is counted in here too
            print("a note could not be written:", exc.strerror, flush=True)

    # -- what the PC sees ---------------------------------------------------------------------------------------------

    def job_state(self, job: dict, n_cards: int) -> dict:
        """One job as the PC's status.json has it, put together from the cards' notes."""
        jid = job["id"]
        try:
            done = read_sure(self.path("claims", f"done_{jid}.json"))
        except OSError:                           # it is done: how is said as soon as that can be read
            return {"status": "RUNNING", "progress": 96.0, "message": CANNOT_READ, "output": "", "begun": True,
                    "waits": True}
        except ValueError:
            done = None
        if done:
            return done
        rows = {n: c["jobs"][jid] for n, c in self.cards().items() if jid in c.get("jobs", {})}
        live = [r for r in rows.values() if r["status"] == "RUNNING"]
        begun = bool(rows)

        def end(status, words=""):
            return {"status": status, "progress": 0.0, "message": words, "output": "", "begun": begun}
        over = self.over()
        failed = {n: r for n, r in rows.items() if r["status"] == "FAILED"}
        full = {n: r for n, r in rows.items() if r["status"] == "STOPPED" and r.get("message")}
        fell = {n for n, k in self.fell.get(jid, {}).items() if k >= FALLS}
        if not live and (over or set(failed) | set(full) | fell | self.out >= set(range(n_cards))):    # nobody is left
            if full:                              # stopped by itself: the server's disk is full
                return end("STOPPED", next(iter(full.values()))["message"])
            if failed:
                return end("FAILED", next(iter(failed.values()))["message"])
            if fell:
                return end("FAILED", AGAIN)
        if over or self.asked("stop_" + jid) and not live:
            if self.asked() or self.asked("stop_" + jid):
                return end("STOPPED", _text(self.path("stop_" + jid)))
            return end("FAILED", over.get("words") or "The server stopped before this job was done")
        frames = self.film(job)
        if frames:
            total, n = frames["last"] - frames["first"] + 1, self.frames_there(jid, frames)
            pct = round(95.0 * n / total, 1)
            if n >= total and live:
                words, pct = max((r["progress"], r["message"]) for r in live)[1], 96.0
            elif n:
                per = [r["per"] for r in live if r.get("per")]
                words = f"Frame {n} of {total} on the server"
                if per:
                    each = 1.0 / sum(1.0 / p for p in per)
                    words += (f" ({each:.1f} s per frame" + (f" on {len(per)} cards" if len(per) > 1 else "")
                              + f", {left_words((total - n) * each)})")
            else:
                words = max(((r["progress"], r["message"]) for r in live), default=(0, "Waiting on the server"))[1]
            return {"status": "RUNNING", "progress": pct, "message": words, "output": "", "begun": begun}
        if live:
            best = max(live, key=lambda r: r["progress"])
            return {**{k: best.get(k, "") for k in ("status", "progress", "message")}, "output": "", "begun": True}
        return {"status": "RUNNING" if begun else "WAITING", "progress": 0.0, "message": "Waiting on the server",
                "output": "", "begun": begun}

    def film(self, job: dict) -> dict | None:
        """Which pictures a film has: {"folder", "first", "last"} once a card has looked at it. The PC compares what came."""
        f = read_json(self.path("claims", f"frames_{job['id']}.json")) if job.get("kind") == "ANIMATION" else None
        if isinstance(f, dict) and P.is_safe(f.get("folder"), 255) and f["folder"].endswith("_" + job["id"]) \
                and type(f.get("first")) is type(f.get("last")) is int and 1 <= f["first"] <= f["last"] < 10**7:
            return f
        return None

    def wants(self) -> dict:
        return {j["id"]: request for j in self.m["jobs"]
                if (request := read_json(self.path("claims", "want_" + j["id"] + ".json")))}

    def confirmed(self, sums: dict, exact=True) -> bool:
        """Rebuild the list from disk, even after restart. Never rely on the incremental list, file times,
        or a client saying only that the job is finished. A repeat can cover an older run too."""
        if not self.over() or not direct(self.path("claims")):
            return False
        try:
            actual = _checked_outputs(self.dir, sums)
            if actual is None:
                return False
            for job in self.m["jobs"]:
                jid = job["id"]
                done = read_sure(self.path("claims", f"done_{jid}.json"))
                if not done:
                    continue
                if not isinstance(done, dict):
                    return False
                rel = done.get("output")
                if rel and rel not in actual and not any(n.startswith(rel + "/") for n in actual):
                    return False
                if job["kind"] == "ANIMATION":
                    film = self.film(job)
                    if not film:
                        return False
                    base = f"out/{jid}/{film['folder']}/"
                    if base + P.FINGERPRINT not in actual or any(
                            base + f"frame_{n:04d}.png" not in actual for n in range(film["first"], film["last"] + 1)):
                        return False
            return not exact or actual == sums.keys()
        except (OSError, ValueError):
            return False

    def frames_there(self, jid: str, frames: dict) -> int:
        try:
            have = set(os.listdir(self.path("out", jid, frames["folder"])))
        except OSError:
            return 0
        return sum(f"frame_{f:04d}.png" in have for f in range(frames["first"], frames["last"] + 1))

    def delivery(self, since):
        """One snapshot. A card publishing its range halfway through a poll cannot give files without it."""
        with self.lock:
            files = self.ready()[since:]
            return {"files": files, "films": dict(self.films), "held": self.held}

    def ready(self) -> list[dict]:
        """The finished files, only ever growing: a film's frames once a card has looked at them (an older film's are
        gone then), its fingerprint before them; everything else of a job once the job is done. Only the folder the cards
        render into (task 0952): one of an older name was sent along, and the PC has it."""
        with self.lock:
            new, held, ids = [], {}, [j["id"] for j in self.m["jobs"]]
            current = {j["id"]: f for j in self.m["jobs"] if (f := self.film(j))}
            self.films.update(current)

            def hold(path):
                bits = os.path.relpath(path, self.dir).replace(os.sep, "/").split("/")
                for jid in bits[1:2] if len(bits) > 1 else ids:
                    held.setdefault(jid, []).append("/".join(bits))
            for top in ("out", "fin"):
                if not direct(self.path(top)):
                    hold(self.path(top))
                    continue
                for d, dirs, names in os.walk(self.path(top), onerror=lambda exc: hold(exc.filename)):
                    for name in list(dirs):
                        if not direct(os.path.join(d, name)) or P.FRAME.fullmatch(name):
                            dirs.remove(name)
                            hold(os.path.join(d, name))
                    dirs[:] = [x for x in dirs if x not in ("_video", "_labels")]
                    for name in names:
                        rel = os.path.relpath(os.path.join(d, name), self.dir).replace(os.sep, "/")
                        jid = rel.split("/")[1]
                        film = bool(P.FRAME.fullmatch(name)) or name == P.FINGERPRINT
                        gate = "frames_" if film and rel.count("/") == 3 and top == "out" else "done_"
                        if os.path.splitext(name)[1].lower() not in P.COMES_BACK or name.startswith(".") \
                                or name.endswith((".tmp.png", ".part.png")) \
                                or gate == "done_" and not os.path.exists(self.path("claims", f"{gate}{jid}.json")):
                            continue
                        if gate == "frames_":
                            if jid not in current:         # which folder it is cannot be read now: said, and tried again
                                hold(os.path.join(d, name))
                                continue
                            if rel.split("/")[2] != current[jid]["folder"]:
                                continue
                        try:
                            st = os.lstat(os.path.join(d, name))
                            if not stat.S_ISREG(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                                hold(os.path.join(d, name))
                                continue
                        except FileNotFoundError:
                            continue
                        except OSError:
                            hold(os.path.join(d, name))
                            continue
                        if self.known.get(rel) != (st.st_size, st.st_mtime_ns):
                            new.append((name != P.FINGERPRINT, rel, st))
            waits = set()                         # folders of a film whose fingerprint cannot be read: it comes first
            for _k, rel, st in sorted(new, key=lambda r: r[:2]):
                folder, name = rel.rsplit("/", 1)
                try:
                    if folder in waits:
                        raise PermissionError
                    sha = P.file_sha(self.path(*rel.split("/")))
                except FileNotFoundError:         # thrown away meanwhile
                    continue
                except OSError:                   # it is there and cannot be read now: said, and tried again
                    hold(self.path(*rel.split("/")))
                    if name == P.FINGERPRINT:
                        waits.add(folder)
                    continue
                self.known[rel] = (st.st_size, st.st_mtime_ns)
                self.files.append({"name": rel, "size": st.st_size, "sha": sha})
            self.held = held
            return self.files

    def not_given(self, rel: str) -> None:
        """A file that was in the list could not be read when the PC came for it: it is looked at once more."""
        with self.lock:
            self.known.pop(rel, None)

    def log(self) -> str:
        out = ""
        for name in sorted(os.listdir(self.dir)):
            if name.startswith("log_"):
                with open(self.path(name), "rb") as fh:
                    fh.seek(max(0, os.path.getsize(self.path(name)) - 20000))
                    out += f"--- {name}\n" + fh.read().decode("utf-8", "replace") + "\n"
        return out


class Farm:
    """The cards, the runs, and who works on what."""

    def __init__(self, root: str, cards: int, apps: dict, threads: int = 0, wrap: list | None = None,
                 quiet: float = 1800.0, keep_days: float = 7.0, keep_free: int = 0):
        self.root, self.n, self.apps, self.threads, self.wrap = root, cards, apps, threads, wrap or []
        self.quiet, self.keep, self.keep_free = quiet, keep_days * DAY, keep_free
        self.procs: dict[int, tuple[Run, subprocess.Popen, float]] = {}
        self.stuck_at: dict[int, float] = {}
        self.clock = (time.time(), time.monotonic())
        self.jumped = 0.0                                  # when this machine's clock was put right last
        self.stuck: dict[int, subprocess.Popen] = {}       # ended, but the system cannot take it away (a driver that hangs)
        self.runs: dict[tuple[str, str], Run] = {}
        self.gone: set = set()                             # runs a newer one with the same jobs took over
        self.stores: dict[str, Store] = {}
        self.lock = threading.RLock()
        self.quit = threading.Event()
        self.tidied = self.again_at = 0.0
        self.unread: dict[tuple[str, str], float] = {}     # runs whose list cannot be read now -> since when
        self.trash: dict[str, str] = {}                    # folders that are to be deleted -> whose
        self.users_left: set[str] = set()                  # users whose folder could not be looked at yet
        self.to_forget: list = []                          # (user, lists of parts) of projects whose render is gone
        users = os.path.join(root, "users")
        os.makedirs(users, exist_ok=True)
        for user in os.listdir(users):
            if P.is_user(user):
                self._look_at(user)
        self.sweep()

    def _look_at(self, user: str, late: bool = False) -> None:
        """A user's runs after a start of the server (``late``: they could not be looked at then)."""
        base = os.path.join(self.root, "users", user, "runs")
        try:
            self.store(user)
            names = os.listdir(base)
        except OSError as exc:
            print("a user's folder cannot be read now:", exc.strerror, flush=True)
            self.users_left.add(user)
            return
        self.users_left.discard(user)
        for rid in names:
            if not P.is_id(rid):                            # half of one (.new), or half deleted (.old)
                if late and rid.endswith(".new"):           # (that one may be coming in right now)
                    continue
                marker = os.path.join(base, rid, "building")
                if rid.endswith(".old") and P.is_id(rid[:-4]) or (
                        rid.endswith(".new") and direct(marker) and _text(marker) == rid):
                    self.trash[os.path.join(base, rid)] = user
            elif (user, rid) not in self.runs:
                self._read_in(user, rid)

    def _read_in(self, user: str, rid: str) -> None:
        """Only a committed deletion can be resumed. Missing metadata never authorizes one."""
        folder, key = os.path.join(self.root, "users", user, "runs", rid), (user, rid)
        late = key in self.unread
        try:
            if not direct(os.path.join(folder, "claims")) or not direct(os.path.join(folder, "manifest.json")):
                raise PermissionError
            if os.path.lexists(os.path.join(folder, DROPPED)):
                self.unread.pop(key, None)
                self.trash[folder] = user
                return
            m = read_sure(os.path.join(folder, "manifest.json"))
            os.stat(os.path.join(folder, "claims"))
        except (OSError, ValueError) as exc:
            if not late:
                print("a run cannot be read now:", type(exc).__name__, flush=True)
            self.unread.setdefault(key, time.time())
            return
        if P.check_manifest(m):
            self.unread.setdefault(key, time.time())
            return
        self.unread.pop(key, None)
        run = Run(folder, user, m)
        ids = {j["id"] for j in m["jobs"]}
        for new in [r for (u, _i), r in self.runs.items() if u == user and r.created > run.created] if late else ():
            same = ids & {j["id"] for j in new.m["jobs"]}   # started again while this one could not be read
            if same:
                self._stop_for_newer(run, same)
        self.runs[key] = run
        if _text(run.path("stop")) == NEWER:
            self.gone.add(key)
            if not run.over():
                run.end(NEWER)
        try:
            self._wake(run)
        except OSError as exc:                              # one run never keeps the others waiting
            print("a run could not be made ready yet:", exc.strerror, flush=True)
            run.asleep = time.time() + AGAIN_S

    @staticmethod
    def _stop_for_newer(run: Run, same: set) -> bool:
        """These jobs of the run were started again. True: that is all of it."""
        whole = {j["id"] for j in run.m["jobs"]} <= same
        for name in ["stop"] if whole else ["stop_" + j for j in same]:       # (its other jobs go on)
            with open(run.path(name), "w", encoding="utf-8") as fh:
                fh.write(NEWER)
        return whole

    def sweep(self) -> None:
        """What could not be deleted or read before, once more. A store has a lock of its own, and a run that comes in holds
        that one first and this one after it: nobody waits for a store while they hold this one, or both stop for ever."""
        with self.lock:
            self.again_at = time.time() + AGAIN_S
            for user in list(self.users_left):
                self._look_at(user, late=True)
            for user, rid in list(self.unread):
                try:
                    self._read_in(user, rid)
                except OSError as exc:
                    print("a run could not be read:", exc.strerror, flush=True)
            for folder, user in list(self.trash.items()):
                self._delete(folder, user)
            stores, todo, self.to_forget = dict(self.stores), self.to_forget, []
        for user, store in stores.items():
            mine = [row for row in todo if row[0] == user]
            if not store.lock.acquire(blocking=False):      # (a big project is put together: the cards never wait for it)
                self.to_forget += mine
                continue
            try:
                for _user, lists in mine:
                    store.forget(lists)
                store.sweep()
            finally:
                store.lock.release()

    def _delete(self, folder: str, user: str, later: bool = True) -> bool:
        """A run's folder goes, its project's files too where that was asked. False: not all of it could be deleted; it is
        said and tried again (task 0945)."""
        if not direct(folder):
            return False
        if later and not folder.endswith(".new"):
            note = os.path.join(folder, DROPPED)
            receipt = read_json(note) if direct(note) else None
            if not isinstance(receipt, dict) or receipt.get("id") != os.path.basename(folder).removesuffix(".old") \
                    or not isinstance(receipt.get("sums"), dict):
                return False
            try:
                if _checked_outputs(folder, receipt["sums"], partial=True) is None:
                    return False
            except OSError:
                return False
        for name in _rest(folder):                          # what says that it is to go, and which files: last
            if name not in ("manifest.json", FORGET, DROPPED):
                _remove(os.path.join(folder, name))
        if not set(_rest(folder)) - {"manifest.json", FORGET, DROPPED}:
            m = read_json(os.path.join(folder, "manifest.json")) if os.path.exists(os.path.join(folder, FORGET)) else None
            _remove(folder)
            if later and m and not os.path.lexists(folder) and not P.check_manifest(m):
                self.store(user)
                self.to_forget.append((user, [f["parts"] for f in m["files"]]))
        if os.path.lexists(folder):
            if folder not in self.trash:
                print("a render could not be deleted yet: it is tried again", flush=True)
            self.trash[folder] = user
            return False
        self.trash.pop(folder, None)
        return True

    @staticmethod
    def _wake(run: Run) -> None:
        """After a start of the server: nothing of the last one lives any more, and a power cut may have cut a frame off,
        so a card looks at them again – not at what is finished: no card comes there any more."""
        for job in run.m["jobs"]:                           # (a power cut can leave an empty note: it is not done)
            try:
                read_sure(run.path("claims", f"done_{job['id']}.json"))
            except ValueError:
                os.remove(run.path("claims", f"done_{job['id']}.json"))
        for name in os.listdir(run.path("claims")):
            jid = name[7:-5] if name.startswith("frames_") else ""
            if name.endswith(".claim") or name.startswith("want_") or jid and not run.over() \
                    and not os.path.exists(run.path("claims", f"done_{jid}.json")):
                os.remove(run.path("claims", name))
        for job in run.m["jobs"]:
            run.fell[job["id"]] = read_fell(run, job["id"])
        for card in run.cards():
            run.settle(card)

    def store(self, user: str) -> Store:
        with self.lock:
            if user not in self.stores:
                os.makedirs(os.path.join(self.root, "users", user, "runs"), exist_ok=True)
                self.stores[user] = Store(os.path.join(self.root, "users", user), self.keep_free)
            return self.stores[user]

    # -- the cards ----------------------------------------------------------------------------------------------------

    def start_card(self, card: int, run: Run) -> None:
        app = self.apps[run.m["app"]]
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GH_", "GITHUB_", "FRESING_"))}
        env.update(app.get("env") or {})
        tmp = run.path(f"tmp_{card}")
        os.makedirs(tmp, exist_ok=True)
        # (this Blender sees this one graphics card only)
        env.update(CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES=str(card), HIP_VISIBLE_DEVICES=str(card),
                   TMPDIR=tmp, TEMP=tmp, TMP=tmp, FRESING_CARD_THREADS=str(self.threads),
                   FRESING_CARD_QUIET=str(self.quiet), FRESING_CARD_PIPE="1")
        cmd = [*self.wrap, *app["command"], run.dir, app["package"], str(card)]    # never a project's name in here
        # its input is a line from this program: it breaks when the server ends, whatever ends it (card.py: ``watch``)
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}
        with open(run.path(f"log_{card}.txt"), "ab") as log:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, env=env,
                                    cwd=run.dir, **kw)
        self.procs[card] = (run, proc, time.time())

    def kill_card(self, card: int) -> None:
        _run, p, _t = self.procs.pop(card)
        try:
            if os.name == "nt":
                p.kill()
            else:
                os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            self.stuck[card] = p
            self.stuck_at[card] = time.time()
            print(f"card {card}: its Blender cannot be ended (the graphics driver hangs?): this card waits", flush=True)

    def hangs(self, card: int) -> bool:
        """No sign of life – a line in its note or its log – for as long as it said it may be quiet."""
        run, _p, started = self.procs[card]
        seen = max(started, self.jumped)
        for name in (f"card_{card}.json", f"log_{card}.txt"):
            try:
                seen = max(seen, os.path.getmtime(run.path(name)))
            except OSError:
                pass
        note = read_json(run.path(f"card_{card}.json"), {}) or {}
        quiet = note.get("quiet") if note.get("pid") == self.procs[card][1].pid else None
        return time.time() - seen > float(quiet or self.quiet)

    def step(self) -> None:
        with self.lock:
            now = (time.time(), time.monotonic())
            if abs((now[0] - self.clock[0]) - (now[1] - self.clock[1])) > 30.0:
                self.jumped = now[0]
            self.clock = now
            for card, p in list(self.stuck.items()):
                if p.poll() is not None:
                    del self.stuck[card]
                    self.stuck_at.pop(card, None)
            for card in list(self.procs):
                run, p, _t = self.procs[card]
                code = p.poll()
                if code is None and run.asked("stop_now"):
                    self.kill_card(card)
                    run.settle(card)
                elif code is None and self.hangs(card):
                    print(f"card {card}: no sign of life from its Blender: it is started again", flush=True)
                    self.kill_card(card)
                    run.died(card)
                elif code is not None and code != 0:           # out of memory, a driver fault, somebody ended it
                    print(f"card {card}: its Blender ended with {code}", flush=True)
                    del self.procs[card]
                    run.died(card)
                elif code == 0:
                    del self.procs[card]
                    note = run.settle(card)
                    if note.get("failed"):                     # what it could not do the others look at again
                        run.failed.add(card)
                        run.look_again()
                    run.idle.add(card)
            for run in sorted(self.runs.values(), key=lambda r: r.created):
                if not run.over():
                    try:
                        self._go_on(run)
                    except Exception as exc:  # noqa: BLE001 - one run never keeps the others waiting
                        print("a run could not go on:", type(exc).__name__, exc, flush=True)
                        run.faults += 1
                        if run.faults >= 10 * TRIES:
                            run.end("The server could not go on with this project")

    def _go_on(self, run: Run) -> None:
        if run.asleep:
            if time.time() < run.asleep:
                return None
            run.asleep = time.time() + AGAIN_S
            self._wake(run)
            run.asleep = 0.0
        if not any(r is run for r, _p, _t in self.procs.values()):
            left, stuck = run.idle | run.out, set(self.stuck)
            if run.asked():
                run.end(STOPPED)
            elif len(run.out) >= self.n:
                run.end(run.why or AGAIN)
            elif run.again and run.idle - run.failed and run.undone():
                run.again, run.idle = False, run.idle & run.failed
            elif left | stuck >= set(range(self.n)):
                if left - stuck or all(time.time() - self.stuck_at.setdefault(c, time.time()) > STUCK_S for c in stuck):
                    run.end("" if left - stuck else "The server's graphics cards do not answer: it has to be started again")
        if not run.over() and run.m["app"] not in self.apps:     # (taken off while the server was off)
            run.end(f"The server does not have Fresing Render {run.m['app']} any more")
        if run.over() or run.asked():
            return None
        for card in range(self.n):
            if card not in self.procs and card not in self.stuck and card not in run.idle | run.out:
                try:
                    self.start_card(card, run)
                except OSError as exc:
                    print(f"card {card}: no Blender:", exc.strerror, flush=True)
                    if exc.errno != errno.ENOSPC:              # trying again does not help
                        return run.end("The server could not start its Blender: it is not where its list says")
                    run.why = "The server could not start its Blender: its disk is full"
                    run.nowhere(card)
        return None

    def tidy(self) -> None:
        """Only unused project files expire. A run awaits the PC's checksums, however long it takes."""
        old = time.time() - self.keep
        with self.lock:
            stores = list(self.stores.values())
        for s in stores:
            s.tidy(old)

    def loop(self) -> None:
        while not self.quit.wait(0.3):
            try:
                self.step()
                if time.time() > self.again_at:
                    self.sweep()
                if time.time() - self.tidied > min(3600.0, self.keep / 4):
                    self.tidied = time.time()
                    self.tidy()
            except Exception as exc:  # noqa: BLE001 - one bad run never stops the others
                print("the server's own fault:", type(exc).__name__, exc, flush=True)
                self.quit.wait(2.0)

    def close(self) -> None:
        self.quit.set()
        with self.lock:
            for card in list(self.procs):
                self.kill_card(card)

    # -- runs ---------------------------------------------------------------------------------------------------------

    def other_version(self, m: dict) -> str:
        """'' or why this PC's app does not fit: a run's list, or the first three lines of one."""
        if m.get("protocol") != P.PROTOCOL:
            return "this app and the server do not speak the same version"
        app = self.apps.get(m.get("app")) if isinstance(m.get("app"), str) else None
        if app is None:
            return (f"it does not have Fresing Render {str(m.get('app'))[:40]}, only {', '.join(sorted(self.apps))}. The same "
                    "version is needed, or the pictures can look different")
        if m.get("blender") != app["blender"]:
            return (f"it renders with Blender {app['blender']}, this PC has {str(m.get('blender'))[:40]}. The same version is "
                    "needed, or the pictures can look different")
        return ""

    def add_run(self, user: str, m: dict) -> None:
        """``ValueError`` in words when it is refused; ``Missing`` when parts are not here."""
        why = P.check_manifest(m) or self.other_version(m)
        if why:
            raise ValueError(why)
        store = self.store(user)
        with store.lock:                                       # (a big project takes a while: others go on meanwhile)
            if (user, m["id"]) in self.runs:
                return                                         # the answer to the first try was lost on the way
            if store.missing(h for f in m["files"] for h in f["parts"]):
                raise Missing()
            base = os.path.join(self.root, "users", user, "runs")
            if not direct(base):
                raise ValueError("the server cannot build a run through a link")
            tmp = tempfile.mkdtemp(suffix=".new", dir=base)
            try:
                with open(os.path.join(tmp, "building"), "x", encoding="utf-8") as fh:
                    fh.write(os.path.basename(tmp))
                again: dict = {}                               # (two frames of a film can be the same picture)
                for f in m["files"]:
                    again[tuple(f["parts"])] = again.get(tuple(f["parts"]), 0) + 1
                for f in m["files"]:
                    to, ps = os.path.join(tmp, *f["to"].split("/")), tuple(f["parts"])
                    again[ps] -= 1
                    if f["to"].startswith("out/"):             # a frame: the run's own, not kept in the store
                        store.take(f["parts"], to, last=not again[ps])
                    else:
                        link(store.file(f["parts"]), to)
                for d in ("out", "fin", "claims", "cache"):
                    os.makedirs(os.path.join(tmp, d), exist_ok=True)
                for j in m["jobs"]:
                    if j.get("offer") and j["kind"] == "ANIMATION":
                        open(os.path.join(tmp, "claims", "offer_" + j["id"]), "x").close()
                with self.lock:
                    m = dict(m, created=time.time())
                    older = self._take_over(user, m, tmp)
                    write_json(os.path.join(tmp, "manifest.json"), m)
                    folder = os.path.join(base, m["id"])
                    if os.path.lexists(folder):
                        raise ValueError("the server already has a folder for this render")
                    os.replace(tmp, folder)
                    self.runs[(user, m["id"])] = Run(folder, user, m)
                    for run in older:
                        self.gone.add((user, run.id))
                        if not run.over():
                            run.end(NEWER)
            except BaseException:
                shutil.rmtree(tmp, ignore_errors=True)
                raise

    def frames(self, user: str, ids: set) -> dict:
        """The finished frames of these jobs that are here, {job: {"<folder>/<name>": sha256}}: a new run of the job takes
        them over (``_take_over``), so the PC does not send them once more."""
        out: dict = {}
        for run in [r for (u, _i), r in list(self.runs.items()) if u == user]:
            for jid in ids & {j["id"] for j in run.m["jobs"]}:
                base = run.path("out", jid)
                if not direct(base):
                    continue
                for d, _dirs, names in os.walk(base):
                    folder = os.path.relpath(d, base)
                    for name in names:
                        if P.FRAME.fullmatch(name) and os.sep not in folder and direct(os.path.join(d, name)):
                            try:
                                out.setdefault(jid, {})[f"{folder}/{name}"] = P.file_sha(os.path.join(d, name))
                            except OSError:
                                pass
        return out

    def _take_over(self, user: str, m: dict, tmp: str) -> list[Run]:
        """The same job again while an older run of it is still here (the PC was off, its disk was full, it was stopped
        while the server did not answer): that run stops and its finished frames go into the new one. Keep the originals
        until the PC confirms their contents too."""
        ids, out = {j["id"] for j in m["jobs"]}, []
        for run in sorted([r for (u, _i), r in self.runs.items() if u == user and (u, r.id) not in self.gone],
                          key=lambda r: -r.created):
            same = ids & {j["id"] for j in run.m["jobs"]}
            if not same:
                continue
            whole = self._stop_for_newer(run, same)
            notes = run.cards()
            for card in [c for c, (r, _p, _t) in self.procs.items() if r is run]:
                if whole or any(notes.get(card, {}).get("jobs", {}).get(j, {}).get("status") == "RUNNING" for j in same) \
                        or not notes.get(card, {}).get("jobs"):
                    self.kill_card(card)
                    run.settle(card)
            for jid in same:
                base = run.path("out", jid)
                for name in os.listdir(base) if direct(base) and os.path.isdir(base) else ():
                    old, new = os.path.join(base, name), os.path.join(tmp, "out", jid, name)
                    if not direct(old) or not direct(os.path.join(old, P.FINGERPRINT)):
                        continue
                    a, b = _text(os.path.join(old, P.FINGERPRINT)), _text(os.path.join(new, P.FINGERPRINT))
                    if not a or b and a != b:
                        continue
                    os.makedirs(new, exist_ok=True)
                    for f in os.listdir(old):
                        src, dst = os.path.join(old, f), os.path.join(new, f)
                        if (P.FRAME.fullmatch(f) or f == P.FINGERPRINT) and not os.path.lexists(dst) \
                                and direct(src) and os.path.isfile(src):
                            # A new film can rewrite its stamp. Never share that inode with the original.
                            if f == P.FINGERPRINT:
                                shutil.copyfile(src, dst)
                            else:
                                link(src, dst)
            if whole:
                out.append(run)
        return out

    def receive(self, run: Run, sums: dict, forget: bool) -> dict:
        """Only the final, settled run can be released. Hash outside the scheduler lock."""
        if not isinstance(sums, dict) or not all(P.is_sha(h) for h in sums.values()) or not run.confirmed(sums):
            return {"deleted": False, "reason": "The server kept the render because it could not match every picture"}
        with self.lock:
            older = [r for key, r in self.runs.items() if key in self.gone and r.user == run.user
                     and r.created < run.created and {j["id"] for j in r.m["jobs"]} <= {j["id"] for j in run.m["jobs"]}]
        kept = False
        for old in older:
            if old.confirmed(sums, exact=False):
                kept |= not self._drop_confirmed(old, sums, forget)
            else:
                kept = True
        deleted = self._drop_confirmed(run, sums, forget)
        return {"deleted": deleted, "older": kept}

    def _drop_confirmed(self, run: Run, sums: dict, forget: bool) -> bool:
        """Commit the receipt before the first removal. Failure leaves the original available for another try."""
        with self.lock:
            if self.runs.get((run.user, run.id)) is not run or not direct(run.dir) or not run.over():
                return False
            try:
                if forget and not os.path.exists(run.path(FORGET)):
                    open(run.path(FORGET), "x").close()
                write_json(run.path(DROPPED), {"id": run.id, "sums": sums})
            except OSError:
                return False
            self.runs.pop((run.user, run.id))
            old = run.dir + ".old"                # (ended in the middle: the next start takes the rest away)
            try:
                os.replace(run.dir, old)
            except OSError:
                old = run.dir
            gone = self._delete(old, run.user, later=False)
            store = self.store(run.user)
        return (store.forget(f["parts"] for f in run.m["files"]) if forget else True) and gone      # (see ``sweep``)


def _rest(folder: str) -> list[str]:
    for _ in range(2):
        try:
            return os.listdir(folder)
        except FileNotFoundError:
            return []
        except OSError:
            try:
                os.chmod(folder, 0o700)
            except OSError:
                pass
    return []


def _remove(path: str) -> None:
    """A file or a folder with all in it. A folder nobody may write to (it is this program's own) is opened first."""
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path, ignore_errors=True)
        if os.path.isdir(path):
            for d, _dirs, _names in os.walk(path):
                try:
                    os.chmod(d, 0o700)
                except OSError:
                    pass
            shutil.rmtree(path, ignore_errors=True)
        return
    try:
        os.remove(path)
    except OSError:
        pass


def read_fell(run: Run, jid: str) -> dict[int, int]:
    d = read_json(run.path("claims", f"fell_{jid}.json"), {})
    return {int(k): v for k, v in d.items()} if isinstance(d, dict) else {}


def _text(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return ""
