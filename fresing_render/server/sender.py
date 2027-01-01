"""On the user's PC, in place of queue_runner.py (task 0878a): the same queue folder in, the same status.json,
done_<job>.json, stop files and PC queue out – so the panel, Stop, Render again and "goes on when the app is closed" are the
app's own. It needs no Blender and no graphics card: Blender's own Python runs it.

    python sender.py <queue folder> <settings file>       {"address": "…", "key": "…"} (blender/server_link.py)
    python sender.py --hello <settings file>              asks the server what it is and prints it as JSON

It sends the parts of the projects and their outside files the server does not have, starts the run, brings every
finished frame back at once into the folder this PC would have rendered it into, and takes the run off the server when
everything is here. It can be ended and started again on the same folder at any moment (``server_run.json``)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time

if __package__:
    from . import parts as P
    from .share import direct, stamp
    from .client import Away, Damaged, Gone, Refused, Server
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import parts as P
    from share import direct, stamp
    from client import Away, Damaged, Gone, Refused, Server

qs, qw = P.core("queue_store"), P.core("queue_words")
picture_file, customer, locations = P.core("picture_file"), P.core("customer"), P.core("locations")

LOOK = float(os.environ.get("FRESING_SENDER_LOOK") or 1.0)       # s between two looks at the server
LACK = float(os.environ.get("FRESING_SENDER_LACK") or 180.0)     # s a finished job waits for files the server cannot give
RECEIPT = ".fresing-received.json"
RUN = "server_run.json"
LEFT = "fresing_server_left.json"        # beside the settings file: runs to stop that could not be told so yet
ENDS = ("DONE", "FAILED", "STOPPED")
AFTER_QUIET = 3 * 3600                   # s, as queue_runner.py
NOT_DELETED = " (the server could not delete its own copy yet: it tries again)"
STAYS_ON = "it rendered on the server"


def read_json(path: str, other):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return other


def write_json(path: str, data, tries: int = 25) -> bool:
    """Windows refuses the swap while the app reads the file: tried again."""
    if not direct(path):
        return False
    for _ in range(tries):
        try:
            fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(data, fh, indent=1)
                os.replace(tmp, path)
                return True
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
        except OSError:
            time.sleep(0.2)
    return False


def awake(on: bool) -> None:
    """Windows does not go to sleep while the project is sent."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))
        except Exception:  # noqa: BLE001
            pass


def alive(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        h = k.OpenProcess(0x00100000, False, pid)         # SYNCHRONIZE
        if not h:
            return False
        try:
            return k.WaitForSingleObject(h, 0) == 0x102   # still running
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def number_words(numbers) -> str:
    """[3, 5, 6, 7] -> "3, 5–7"; of many pieces the first six."""
    rows: list[list[int]] = []
    for n in sorted(numbers):
        if rows and n == rows[-1][1] + 1:
            rows[-1][1] = n
        else:
            rows.append([n, n])
    out = ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in rows[:6])
    rest = sum(b - a + 1 for a, b in rows[6:])
    return out + (f" and {rest} more" if rest else "")


def left_file(state: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(state)), LEFT)


def destination(server, hello: dict) -> str:
    """Identify the account even after a new key. Keep addresses, names and keys out of the run folder."""
    user = hello.get("user")
    if not P.is_user(user):
        raise Refused("The render server did not give a user name")
    return hashlib.sha256(json.dumps([server.host.lower(), server.port, user]).encode()).hexdigest()


def edit_left(path: str, change) -> bool:
    """The app and several senders can change the same list. Never hold the lock over a server call."""
    try:
        lock = qs._lock(path)
        if not lock:
            return False
        try:
            rows = read_json(path, None) if os.path.exists(path) else []
            return isinstance(rows, list) and write_json(path, change(rows))
        finally:
            os.remove(lock)
    except OSError:
        return False


def note_left(path: str, note: dict) -> bool:
    rid, target = note.get("id"), note.get("destination")
    if not P.is_id(rid) or not P.is_sha(target):
        return False
    row = {"id": rid, "destination": target}
    return edit_left(path, lambda rows: rows if row in rows else rows + [row])


def leave(qdir: str, state: str) -> bool:
    """Stop now a second time. Settings may already point elsewhere, so use the sender's saved destination."""
    return note_left(left_file(state), read_json(os.path.join(qdir, RUN), {}) or {})


def stop_left(server, path: str, target: str) -> None:
    # Old bare ids have no known owner. Never guess which account they belong to.
    done = []
    for row in read_json(path, []) or []:
        if isinstance(row, dict) and row.get("destination") == target and P.is_id(row.get("id")):
            try:
                server.ask("POST", f"/runs/{row['id']}/stop_now")
            except Gone:
                pass
            done.append(row)
    if done:
        edit_left(path, lambda rows: [r for r in rows if r not in done])


def for_jobs(rows: dict, jobs: list[dict]) -> dict:
    """One shared copy, only the uses of jobs actually starting. Never send the local selection rules."""
    info = rows["inputs"]
    uses, stills = {"*"}, set()
    for job in jobs:
        kind = job["kind"]
        film = job.get("animation", "")
        if kind in ("ANIMATION", "TEST"):
            uses.update(("build:" + film, "finish:" + film, "world:" + info["starts"].get(film, "")))
            piece = job.get("piece")
            if kind == "ANIMATION":
                uses.add("encode:" + film)
                if not piece or piece[0] <= 1 or film in info.get("keep_cards", ()):
                    uses.add("movie:" + film)
        else:
            shot = job.get("shot", "") if kind == "STILL" else ""
            uses.add("world:" + shot)
            if kind == "STILL":
                uses.add("still")
                stills.add(str(info.get("stills", {}).get(shot)))
            if film := info["frames"].get(shot):
                uses.update(("build:" + film, "world:" + info["starts"].get(film, "")))
            elif info["baked"]:
                uses.add("build:" + info["baked"])
        if job.get("watermark") and (kind == "STILL" or film in info.get("mp4", ())):
            uses.add("watermark")
    files = [r for r in rows["files"] if not uses.isdisjoint(r["uses"])]
    # One path may be used both as a still and as the first of a sequence, with different relative spellings.
    most = {}
    just_stills = all(j["kind"] == "STILL" for j in jobs)
    for r in files:
        paths = r["files"]
        if just_stills and stills <= r.get("stills", {}).keys():
            paths = [path for frame in stills for path in r["stills"][frame]]
        most.setdefault(r["full"], set()).update(paths)
    return dict(rows, files=[dict(r, files=sorted(most[r["full"]])) for r in files],
                cache=[r for r in rows["cache"] if not uses.isdisjoint(r["uses"])])


class Sender:
    def __init__(self, qdir: str, state: str, review=None):
        self.review = review
        self.qdir, self.left_file = qdir, left_file(state)
        with open(os.path.join(qdir, "queue.json"), encoding="utf-8") as fh:
            self.q = json.load(fh)
        self.jobs = {j["id"]: j for j in self.q["jobs"]}
        self.folders: dict[str, list[str]] = {}          # task 0952: where a film's pictures are that this PC had before
        self.note = read_json(os.path.join(qdir, RUN), {}) or {}         # {"id", "started", "got": {name: [sha, path]}, "folders"}
        self.earlier_sizes = self.note.get("earlier_sizes")
        import platform
        self.status = {"pid": os.getpid(), "host": platform.node(), "running": True, "started": time.time(),
                       "server": True, "jobs": {}}
        before = (read_json(os.path.join(qdir, "status.json"), {}) or {}).get("jobs", {}) if self.note else {}
        for jid in self.jobs:
            old = before.get(jid) or {}
            self.status["jobs"][jid] = old if old.get("status") in ENDS else \
                {"status": "WAITING", "progress": 0.0, "message": "Waiting", "output": ""}
        self.keep_there = bool(self.note.get("keep")) or any(
            st["status"] in ("STOPPED", "FAILED") for st in self.status["jobs"].values())
        self.earlier = self.note.get("earlier", {})
        self.answered = set()
        self.listed: dict[str, dict] = {}                # job -> {the server's name: its row} of the files it gave out
        self.lacks: dict[str, float] = {}                # job that is done but not all here -> since when
        self.began = {jid for jid, st in self.status["jobs"].items() if st["status"] in ENDS}
        self.write()
        self.server, self.refused = None, None
        try:
            self.server = Server(read_json(state, {}) or {}, self.away, self.asked_stop)
        except Refused as exc:                           # an address or a key that is none: said by ``work``
            self.refused = exc

    # -- the queue folder, as queue_runner.py writes it ---------------------------------------------------------------

    def there(self, name: str) -> bool:
        return os.path.exists(os.path.join(self.qdir, name))

    def asked_stop(self) -> bool:
        return self.there("stop")

    def write(self, tries: int = 5) -> None:
        write_json(os.path.join(self.qdir, "status.json"), self.status, tries)

    def save_note(self) -> None:
        if not write_json(os.path.join(self.qdir, RUN), self.note):
            raise OSError("The PC could not save which render is on the server")

    def keep(self):
        self.keep_there = True
        self.note["keep"] = True
        self.save_note()

    def open_jobs(self) -> list[str]:
        return [jid for jid, st in self.status["jobs"].items() if st["status"] not in ENDS]

    def say(self, words: str) -> None:
        for jid in self.open_jobs():
            self.status["jobs"][jid]["message"] = words
        self.write()

    def away(self, words: str) -> None:
        if words:
            self.say(words)
        print(words or "The server answers again", flush=True)

    def end(self, jid: str, status: str, words: str, output: str = "") -> None:
        if jid in self.earlier and self.earlier[jid] not in words:
            words += " (earlier files kept in " + self.earlier[jid] + ")"
        st = self.status["jobs"][jid]
        if st["status"] == "DONE" and status != "DONE":
            # The panel prefers this fallback over status.json, also after a late verification failure.
            write_json(os.path.join(self.qdir, f"done_{jid}.json"), {})
        st.update(status=status, message=words, output=output,
                  progress=100.0 if status == "DONE" else 0.0 if status in ("FAILED", "WAITING") else st["progress"])
        if status == "DONE":                             # the app trusts it even when a later status is lost
            write_json(os.path.join(self.qdir, f"done_{jid}.json"), {"output": output, "message": words})
        print(f"[{self.jobs[jid].get('label') or jid}] {status}: {words}", flush=True)
        self.write()
        if self.q.get("store") and status in ENDS and not self.there("skip_" + jid):
            try:
                qs.edit(self.q["store"], lambda d: qs.update(d, jid, status=status, message=words, output=output,
                                                             progress=st["progress"]))
            except Exception as exc:  # noqa: BLE001 - the app reads status.json too
                print("the PC queue could not be written:", exc, flush=True)

    def end_stopped(self) -> None:
        """Task 0852g: Stop stops what renders (nothing began yet: the first job); the others stay waiting."""
        left = self.open_jobs()
        first = [] if self.began else [j for j in left if not self.there("skip_" + j)][:1]
        for jid in left:
            if self.there("skip_" + jid):
                self.end(jid, "STOPPED", "Removed from the queue")
            elif jid in self.began or jid in first or self.there("stop_" + jid):
                self.end(jid, "STOPPED", qw.stopped_words(self.jobs[jid].get("kind", "")))
            else:
                self.end(jid, "WAITING", "Waiting")

    def wait_turn(self) -> bool:
        """The later start and the render before this one, as queue_runner.py. False: stopped meanwhile."""
        at = float(self.q.get("start_at") or 0.0)
        if at > time.time():
            self.say(f"Waits for the start at {time.strftime('%H:%M', time.localtime(at))}")
            while time.time() < at and not self.asked_stop():
                time.sleep(min(1.0, max(0.05, at - time.time())))
        after = self.q.get("after") or {}
        if after.get("dir") and not self.asked_stop():
            pid = int(after.get("pid", 0) or 0)
            self.say("Waits for the render before it")
            while not self.asked_stop():
                st = read_json(os.path.join(after["dir"], "status.json"), {}) or {}
                last = max((os.path.getmtime(p) for n in ("status.json", "log.txt")
                            if os.path.exists(p := os.path.join(after["dir"], n))), default=0)
                if not (st.get("running") and st.get("pid") == pid and alive(pid)
                        and time.time() - last < AFTER_QUIET):
                    break
                time.sleep(2.0)
        if self.asked_stop():                            # nothing had begun: all of them stay waiting
            for jid in self.open_jobs():
                self.end(jid, "WAITING", "Waiting")
            return False
        self.say("Waiting")
        return True

    # -- there --------------------------------------------------------------------------------------------------------

    def gather(self) -> tuple[dict, dict]:
        """The run's list and where each part is, by checksum, file, start and length."""
        self.sizes = {}
        files, where, by_blend, outside, known, bad = [], {}, {}, {}, {}, {}

        def add(path: str, to: str) -> str:
            if path not in known:
                rows = P.parts(path)
                self.sizes[path] = sum(n for _h, _at, n in rows)
                for h, at, n in rows:
                    where.setdefault(h, (path, at, n))
                known[path] = [h for h, _a, _n in rows]
            files.append({"to": to, "parts": known[path]})
            return to
        jobs, k = [], 0
        self.folders = {}
        selected = {}
        for jid in self.open_jobs():
            j = self.jobs[jid]
            if self.there("skip_" + jid):
                self.end(jid, "STOPPED", "Removed from the queue")
                continue
            blend = j.get("blend") or self.q.get("blend") or ""
            selected.setdefault(blend, []).append(j)
        for jid in self.open_jobs():
            j = self.jobs[jid]
            blend = j.get("blend") or self.q.get("blend") or ""
            name = j.get("name") or "the project"
            if blend in bad:
                self.end(jid, "FAILED", bad[blend])
                continue
            if blend not in by_blend:
                rows = read_json(blend + P.OUTSIDE, None)
                if not os.path.isfile(blend) or not isinstance(rows, dict):
                    self.end(jid, "FAILED", f"The queue has no copy of '{name}' for the server: open the project and add "
                                            "the job again")
                    continue
                if rows.get("refuse"):
                    self.end(jid, "FAILED", rows["refuse"])
                    continue
                if not isinstance(rows.get("inputs"), dict):
                    self.end(jid, "FAILED", f"Open '{name}' and add the job again to check which files it needs")
                    continue
                rows = for_jobs(rows, selected[blend])
                # (a file that went away since: this project's jobs end here, the others go on)
                gone = [f for f in (*(f for row in rows["files"] for f in row["files"]),
                                    *(row["full"] for row in rows["cache"])) if not os.path.isfile(f)]
                if gone:
                    bad[blend] = (f"A file '{name}' uses is not there any more: {gone[0]}. Put it back, or open the project "
                                  "and add the job again")
                    self.end(jid, "FAILED", bad[blend])
                    continue
                n = len(by_blend)
                to = by_blend[blend] = add(blend, f"projects/{n}/{P.safe_name(os.path.basename(blend)) or 'project.blend'}")
                said, full = {}, {}
                for row in rows["files"]:                # one folder per path the project says (server_link.py)
                    k += 1
                    named, names = P.safe_row(row["full"], row["files"])
                    for one, name_ in zip(row["files"], names):
                        add(one, f"files/{k}/{name_}")
                    said[row["said"]] = f"files/{k}/{named}"
                    full.setdefault(P.pc_path(row["full"], rows["home"]), said[row["said"]])
                for row in rows["cache"]:                # (two projects can share one)
                    if all(f["to"] != "cache/" + row["to"] for f in files):
                        add(row["full"], "cache/" + row["to"])
                outside[to] = {"home": rows["home"], "said": said, "full": full}
            if j["kind"] == "ANIMATION":
                # Only the card knows the built film's stamp and length. Offer no paths or pictures yet.
                folders = [d for d, names in qs.film_folders(j) if names and direct(d)]
                if folders:
                    self.folders[jid] = folders
            jobs.append({x: j[x] for x in P.JOB_KEYS if j.get(x) is not None}
                        | {"blend": by_blend[blend], "customer": bool(j.get("finished_dir")), "offer": jid in self.folders})
        return {"protocol": P.PROTOCOL, "app": self.q.get("app", ""), "blender": self.q.get("blender", ""),
                "files": files, "jobs": jobs, "outside": outside}, where

    def reuse(self, jid: str, want: dict) -> None:
        """Only missing numbers, once each, from this job's folders with the card's exact stamp."""
        token = want["token"]
        if token in self.answered or self.status["jobs"][jid]["status"] in ENDS:
            return
        path = f"/runs/{self.note['id']}/reuse/{jid}"
        piece = self.jobs[jid].get("piece") or [1, 10**7]
        missing = {n for n in want["missing"] if type(n) is int and piece[0] <= n <= piece[-1]}
        # The card asks after queue._film has checked the old pictures on the server. Check these too.
        size = re.search(r"_(\d+)x(\d+)_[^_]+_" + re.escape(jid) + "$", want["folder"])
        expected = tuple(map(int, size.groups())) if size else None
        for folder in self.note.get("folders", {}).get(jid, ()):
            try:
                if not P.is_sha(want["stamp"]) or stamp(folder) != want["stamp"]:
                    continue
                record = os.path.join(folder, RECEIPT)
                if not direct(record):
                    continue
                before = read_json(record, {}) if os.path.lexists(record) else None
            except OSError:
                continue
            for n in sorted(missing):
                if self.asked_stop() or self.there("stop_" + jid):
                    return
                name = f"frame_{n:04d}.png"
                src = os.path.join(folder, name)
                if not direct(src) or not os.path.isfile(src):
                    continue
                try:
                    if self.earlier_sizes is not None and self.earlier_sizes.get(src) != os.path.getsize(src):
                        continue
                    sha = P.file_sha(src)
                    if before is not None and (not isinstance(before, dict) or before.get("stamp") != want["stamp"]
                                                or not isinstance(before.get("frames"), dict) or before["frames"].get(name) != sha):
                        continue
                    picture_file.check(src, expected)
                    parts = P.parts(src)
                    # Another project may have taken over the folder during the previous upload.
                    if stamp(folder) != want["stamp"] or not direct(src):
                        break
                    picture = open(src, "rb")
                except (OSError, picture_file.Broken):
                    continue
                with picture:
                    digest = hashlib.sha256()
                    for h, at, size in parts:
                        picture.seek(at)
                        data = picture.read(size)
                        if hashlib.sha256(data).hexdigest() != h:
                            break
                        digest.update(data)
                        self.server.send_part(h, data)
                    if digest.hexdigest() != sha:
                        continue
                reply = self.server.ask("POST", path, {"token": token, "number": n, "sha": sha,
                                                       "parts": [h for h, _, _ in parts]})
                if reply.get("expired"):
                    return
                missing.remove(n)
        self.server.ask("POST", path, {"token": token, "end": True})
        self.answered.add(token)

    def confirm(self) -> bool:
        """The desktop shows the actual gathered paths. Wait before even asking which file parts are missing."""
        if not self.review:
            return True
        pid, ticket = self.review
        path = os.path.join(self.qdir, ticket + ".review")
        earlier = {}
        for jid, folders in self.folders.items():
            first, last = self.jobs[jid].get("piece") or (1, 10**7)
            for folder in folders:
                try:
                    for name in sorted(os.listdir(folder)):
                        if not P.FRAME.fullmatch(name):
                            continue
                        n = int(name[6:-4])
                        src = os.path.join(folder, name)
                        if first <= n <= last and name == f"frame_{n:04d}.png" and direct(src) and os.path.isfile(src):
                            earlier[src] = os.path.getsize(src)
                except OSError:
                    continue  # never offer an unlisted frame
        self.earlier_sizes = earlier
        data = {"address": f"{self.server.host}:{self.server.port}", "files": self.sizes, "earlier": earlier,
                "bytes": sum(self.sizes.values()) + sum(earlier.values())}
        self.say("Check the files for the server and click Send")
        try:
            if not write_json(path, data):
                raise Refused("The list of files could not be shown. Nothing was sent")
            while not self.asked_stop() and alive(pid) and os.path.isfile(path):
                answer = read_json(path + ".answer", None)
                if answer is not None:
                    return answer is True
                time.sleep(0.2)
            return False
        finally:
            for tmp in (path, path + ".answer"):
                try:
                    os.remove(tmp)
                except OSError:
                    pass

    def send(self, target: str) -> bool:
        """Everything the server needs, and the start of the run. False: no job is left to render."""
        t0 = time.time()
        self.say("Asking the server")
        self.server.ask("POST", "/may", {"protocol": P.PROTOCOL, "app": self.q.get("app", ""),
                                         "blender": self.q.get("blender", "")})
        self.say("Reading the project for the server")
        m, where = self.gather()
        if not m["jobs"]:
            return False
        if not self.confirm():
            for jid in self.open_jobs():
                self.end(jid, "WAITING", "Nothing sent. Start the queue to check the files again")
            return False
        if self.asked_stop() or any(self.there("skip_" + j["id"]) for j in m["jobs"]):
            self.end_stopped()
            return False
        m["id"] = os.urandom(16).hex()
        self.note = {"id": m["id"], "destination": target, "started": False, "got": {}, "folders": self.folders}
        if self.earlier_sizes is not None:
            self.note["earlier_sizes"] = self.earlier_sizes
        self.save_note()                                 # before the server knows it: never a run nobody knows
        sent = 0
        for _ in range(5):                               # (a part can get lost there between the two questions)
            need = self.server.ask("POST", "/missing", sorted(where))
            need = [h for h in need if h in where]
            total, done = sum(where[h][2] for h in need) or 1, 0
            for h in need:
                if self.asked_stop():
                    raise Away("Stopped")
                path, at, n = where[h]
                with open(path, "rb") as fh:
                    fh.seek(at)
                    data = fh.read(n)
                if hashlib.sha256(data).hexdigest() != h:
                    raise Refused("A file changed after the list was made. Start the job again")
                self.server.send_part(h, data)
                done += n
                sent += n
                self.say(f"Sending the project to the server: {done / 1e6:.0f} of {total / 1e6:.0f} MB")
            if self.asked_stop():
                raise Away("Stopped")
            self.say("The server puts the project together")
            try:
                self.server.ask("POST", "/runs", m, wait=3600)
                break
            except Refused as exc:
                if not getattr(exc, "missing", False):
                    raise
        else:
            raise Refused("The server lost parts of the project again and again: its disk may be failing")
        self.note.update(started=True, seconds=round(time.time() - t0, 2), files=len(m["files"]),
                         bytes=sum(n for _p, _a, n in where.values()), new_bytes=sent, sent_bytes=self.server.sent)
        self.save_note()
        print("sent:", json.dumps({k: v for k, v in self.note.items() if k not in ("id", "got", "folders", "earlier", "earlier_sizes")}), flush=True)
        return True

    # -- and back -----------------------------------------------------------------------------------------------------

    def home(self, rel: str, folder: bool = False) -> tuple[str, str]:
        """(job, where a file of the server belongs here): out/<job>/… in the job's folder, fin/<job>/… in the
        customer's; ``folder``: it can be the folder of a film's pictures. The server is not trusted with names either."""
        bits = rel.split("/") if isinstance(rel, str) else []
        if len(bits) < 3 or bits[0] not in ("out", "fin") or bits[1] not in self.jobs or len(bits) > 8 \
                or not all(P.is_safe(b, 255) for b in bits[2:]) \
                or not folder and os.path.splitext(bits[-1])[1].lower() not in P.COMES_BACK:
            raise Refused("The server sent a file name this PC does not take")
        job = self.jobs[bits[1]]
        base = job["out_dir"] if bits[0] == "out" else job.get("finished_dir") or job["out_dir"]
        return bits[1], os.path.join(base, *bits[2:])

    def preserve(self, jid, path):
        """Keep a conflicting file under a fresh name. A stamp or a name alone never proves ownership."""
        if not os.path.lexists(path):
            return
        if not direct(path) or not os.path.isfile(path):
            raise Refused(f"The PC cannot safely move {path}. The render stays on the server")
        base = os.path.dirname(path)
        folder = self.earlier.get(jid)
        if not folder or not direct(folder) or os.path.lexists(os.path.join(folder, os.path.basename(path))):
            folder = tempfile.mkdtemp(prefix="Earlier files ", dir=base)
            self.earlier[jid] = folder
            self.note["earlier"] = self.earlier
            self.save_note()
        os.rename(path, os.path.join(folder, os.path.basename(path)))

    def record(self, jid, folder, mark, frames):
        """Remember which earlier pictures still have the bytes the server gave us, even for Render again."""
        path = os.path.join(folder, RECEIPT)
        if not direct(path):
            raise Refused(f"The PC cannot safely write {path}. The render stays on the server")
        if os.path.lexists(path):
            old = read_json(path, None)
            if not isinstance(old, dict) or not isinstance(old.get("frames"), dict) or not P.is_sha(old.get("stamp")):
                self.preserve(jid, path)
            elif old["stamp"] == mark:
                frames = old["frames"] | frames
        if not write_json(path, {"stamp": mark, "frames": frames}, tries=2):
            raise Refused("The PC could not save the picture checksums. The render stays on the server")

    def fetch(self, f: dict) -> None:
        rel, size, sha = f["name"], f["size"], f["sha"]
        jid, to = self.home(rel)
        if type(size) is not int or not P.is_sha(sha):
            raise Refused("The server sent a file this PC does not take")
        if self.status["jobs"][jid]["status"] in ENDS:
            return
        if not direct(to):
            raise Refused(f"The PC cannot safely write through a link at {to}. The render stays on the server")
        name = os.path.basename(to)
        frame = rel.startswith("out/") and (P.FRAME.fullmatch(name) or name == P.FINGERPRINT)
        if frame and not (rel.count("/") == 3 and rel.split("/")[2].endswith("_" + jid)):      # never another job's film
            raise Refused("The server sent a file name this PC does not take")
        got = self.note.setdefault("got", {}).get(rel)
        if got and got[0] == sha and self.same(got[1], size, sha) or frame and self.same(to, size, sha):
            return                                       # brought before this program was started again
        if not frame and self.kept(rel, to, size, sha):
            return
        picture_file.make_folder(os.path.dirname(to))
        # (the same name after this program was ended in the middle: nothing half stays behind)
        if frame and name != P.FINGERPRINT and not os.path.exists(to):
            for folder in self.note.get("folders", {}).get(jid, ()):      # task 0952: made before, under another name
                if self.same(os.path.join(folder, name), size, sha) and picture_file.same_file(os.path.join(folder, name), to):
                    return
        fd, part = tempfile.mkstemp(prefix=".fr", dir=os.path.dirname(to))
        os.close(fd)
        try:
            self.server.fetch(f"/runs/{self.note['id']}/file/{rel}", part, size, sha)
            if os.path.splitext(name)[1].lower() in (".png", ".jpg", ".jpeg"):
                picture_file.check(part)
            if frame:
                if name == P.FINGERPRINT:
                    folder = os.path.dirname(to)
                    film = self.film(jid)
                    with open(part, "rb") as fh:
                        mark = hashlib.sha256(fh.read().strip()).hexdigest()
                    if not film or film[0] != rel.rsplit("/", 1)[0]:
                        raise Refused("The server kept the render because it could not identify the film's pictures")
                    self.record(jid, folder, mark, {})
                    # Quarantine only collisions in this film. An unrelated picture stays where it is.
                    for old in os.listdir(folder):
                        if P.FRAME.fullmatch(old) and film[2] <= int(old[6:-4]) <= film[3]:
                            self.preserve(jid, os.path.join(folder, old))
                self.preserve(jid, to)
                picture_file.when_free(picture_file._rename_new, part, to)
            else:
                self.note.setdefault("keeps", {})[rel] = sha       # said before: this program can be ended in between
                self.save_note()
                out = picture_file.put(part, to, move=True)
                self.note["got"][rel] = [sha, out]
                self.save_note()
        finally:
            if os.path.exists(part):
                picture_file.when_free(os.remove, part)

    def kept(self, rel: str, to: str, size: int, sha: str) -> bool:
        """This program was ended after it put the file here and before it could note the name it got."""
        if self.note.get("keeps", {}).get(rel) != sha:
            return False
        stem, ext = os.path.splitext(os.path.basename(to))
        try:
            names = [n for n in sorted(os.listdir(os.path.dirname(to))) if n.startswith(stem) and n.endswith(ext)]
        except OSError:
            return False
        for n in names:
            path = os.path.join(os.path.dirname(to), n)
            if self.same(path, size, sha):
                self.note["got"][rel] = [sha, path]
                self.save_note()
                return True
        return False

    @staticmethod
    def same(path: str, size: int, sha: str) -> bool:
        try:
            return direct(path) and os.path.isfile(path) and os.path.getsize(path) == size and P.file_sha(path) == sha
        except OSError:
            return False

    def give_up(self, jid: str, exc: Exception) -> None:
        """This PC cannot take the job's files: it ends here with the reason, the others go on."""
        self.keep()
        why = picture_file.words(exc)
        kept = f"The render stays on the server – make room, then {qw.AGAIN}: it goes on where it stopped"
        if why == picture_file.FULL:
            drive = os.path.splitdrive(os.path.abspath(self.jobs[jid]["out_dir"]))[0] or self.jobs[jid]["out_dir"]
            self.end(jid, "STOPPED", f"Stopped: {why} ({drive}). {kept}{self.missing_words(jid)}")
        else:
            self.end(jid, "FAILED", f"Not finished: {why}. The render stays on the server – {qw.AGAIN} goes on where it "
                                    "stopped" + self.missing_words(jid))
        self.server.ask("POST", f"/runs/{self.note['id']}/stop/{jid}")

    # -- is all of it here? (task 0945) -------------------------------------------------------------------------------

    def bring(self, f: dict) -> None:
        jid = self.home(f["name"])[0]
        try:
            self.fetch(f)
        except Damaged as exc:                           # this file never arrives whole: the other jobs go on
            self.give_up(jid, exc)
        except (OSError, picture_file.Broken) as exc:
            self.give_up(jid, exc)
        except Refused as exc:
            if getattr(exc, "code", 0) not in (404, 423):    # thrown away there meanwhile, or it cannot be read now: it
                raise                                    # comes into the list again

    def film(self, jid: str, said=None) -> tuple[str, str, int, int] | None:
        """(the server's folder, the folder here, first, last) of a film's pictures; the note keeps what the server said."""
        note = self.note.setdefault("films", {})
        if isinstance(said, dict) and [said.get(k) for k in ("folder", "first", "last")] != note.get(jid):
            folder, a, b = (said.get(k) for k in ("folder", "first", "last"))
            if P.is_safe(folder, 255) and folder.endswith("_" + jid) and type(a) is type(b) is int and 0 <= a <= b < 10**7:
                note[jid] = [folder, a, b]
                self.save_note()
        if jid not in note:
            return None
        folder, a, b = note[jid]
        return f"out/{jid}/{folder}", os.path.join(self.jobs[jid]["out_dir"], folder), a, b

    def no_pictures(self, jid: str, failed=None) -> list[int]:
        """The numbers of a film's pictures that are not on this PC."""
        film = self.film(jid)
        if film is None:
            return []
        listed = self.listed.get(jid, {})
        bad = set(self.not_here(jid) if failed is None else failed)
        gone = []
        for n in range(film[2], film[3] + 1):
            name = f"frame_{n:04d}.png"
            rel = f"{film[0]}/{name}"
            if rel not in listed or rel in bad:
                gone.append(n)
        return gone

    def not_here(self, jid: str, rel: str = "") -> list[str]:
        """What the server gave out for this job, or says it made (``rel``), and is not on this PC as it was there."""
        out = []
        for name, f in self.listed.get(jid, {}).items():
            to, got = self.home(name)[1], self.note.get("got", {}).get(name)
            if name.startswith("out/") and (P.FRAME.fullmatch(os.path.basename(to)) or os.path.basename(to) == P.FINGERPRINT):
                ok = self.same(to, f["size"], f["sha"])
            else:
                ok = bool(got) and got[0] == f["sha"] and self.same(got[1], f["size"], f["sha"])
            if not ok:
                out.append(name)
        if rel and os.path.splitext(rel)[1].lower() in P.COMES_BACK and rel not in self.listed.get(jid, {}):
            out.append(rel)
        return out

    def missing_words(self, jid: str) -> str:
        """" Pictures 3, 5–7 of 1–12 are not here." for a film that ends without all of them."""
        gone, film = self.no_pictures(jid), self.film(jid)
        if not gone:
            return ""
        return f". Not here: picture{'s' if len(gone) > 1 else ''} {number_words(gone)} of {film[2]}–{film[3]}"

    def all_here(self, jid: str, new: dict, held: list) -> bool:
        """Before a job ends as the server says: what it made is on this PC. What is not is fetched again; what the server
        cannot give is waited for, ``LACK`` s at most, then the job says which it is and the server keeps the run."""
        done, rel = new["status"] == "DONE", new.get("output") or ""
        names = self.not_here(jid, rel if done else "")
        retried = False
        for name in names:
            if name not in self.listed.get(jid, {}):
                continue
            retried = True
            self.bring(self.listed[jid][name])
            if self.status["jobs"][jid]["status"] in ENDS:
                return False
        if retried:
            names = self.not_here(jid, rel if done else "")
        film = self.film(jid)
        gone = self.no_pictures(jid, names) if done else []
        unknown = done and self.jobs[jid]["kind"] == "ANIMATION" and not film
        if done and film and film[0] + "/" + P.FINGERPRINT not in self.listed.get(jid, {}):
            names.append(P.FINGERPRINT)
        how = bool(new.get("waits"))
        if not (names or held or gone or how or unknown):
            if film and film[0] + "/" + P.FINGERPRINT in self.listed.get(jid, {}):
                try:
                    self.remember_frames(jid, film)
                except (OSError, Refused) as exc:
                    self.give_up(jid, exc)
                    return False
            self.lacks.pop(jid, None)
            return True
        since = self.lacks.setdefault(jid, time.time())
        one = next((os.path.basename(n) for n in [*names, *held] if not P.FRAME.fullmatch(n.rsplit("/", 1)[-1])), "")
        what = " and ".join(w for w in (one, f"picture{'s' if len(gone) > 1 else ''} {number_words(gone)}" if gone else "") if w) \
            or ("the end of this job" if how else "some of its files")
        if (unknown and not names) or any(h.endswith("/" + P.FINGERPRINT) for h in held):
            what = "the picture list"
        if time.time() - since < LACK and not self.asked_stop() and new["status"] != "STOPPED":
            self.status["jobs"][jid].update(status="RUNNING", progress=96.0,
                                            message=f"The server cannot give {what} yet – trying again")
            return False
        self.keep()
        if done or how:
            self.end(jid, "FAILED", f"The server made it, but could not give {what}. What is here stays, the rest is kept on the "
                                    f"server – {qw.AGAIN} makes what is missing")
            return False
        return True                                      # it ends as it is; the server keeps what it could not give

    def done(self, jid: str, new: dict) -> None:
        job, rel, words = self.jobs[jid], new.get("output") or "", str(new.get("message") or "")
        out = ""
        if rel:
            out = self.home(rel, folder=True)[1]
            if os.path.splitext(out)[1].lower() not in P.COMES_BACK and not os.path.isdir(out):
                raise Refused("The server sent a file name this PC does not take")
            got = self.note.get("got", {}).get(rel)
            if got:
                words = words.replace(os.path.basename(out), os.path.basename(got[1]))
                out = got[1]
            if words.startswith("Saved ") and customer.is_customer_folder(os.path.dirname(out)):
                words = customer.saved_words(out)
        if job.get("also_dir") and job.get("kind") != "TEST" and out and os.path.exists(out):
            try:
                locations.copy_output(out, job["also_dir"])
                words += " (and a copy)"
            except Exception as exc:  # noqa: BLE001 - the output itself is saved
                words += f" (the copy to {job['also_dir']} failed: {picture_file.words(exc)})"
        self.end(jid, "DONE", words, out)

    def tell_stops(self, told: set) -> None:
        rid = self.note["id"]
        for name in ("stop_now", "stop"):
            if name not in told and self.there(name):
                self.server.ask("POST", f"/runs/{rid}/{name}")
                told.add(name)
        for jid in self.open_jobs():
            for pre in ("stop_", "skip_"):
                if pre + jid not in told and self.there(pre + jid):
                    self.server.ask("POST", f"/runs/{rid}/stop/{jid}")
                    told.add(pre + jid)

    def follow(self) -> None:
        seen, epoch, told, rid = 0, "", set(), self.note["id"]
        while True:
            self.tell_stops(told)
            st = self.server.ask("GET", f"/runs/{rid}?since={seen}")
            if st["epoch"] != epoch:                     # the server was started again: so does its list of files
                again, epoch, seen, self.listed = bool(epoch), st["epoch"], 0, {}
                if again:
                    continue
            films, held = (x if isinstance(x, dict) else {} for x in (st.get("films"), st.get("held")))
            for jid in films:
                if jid in self.jobs:
                    self.film(jid, films[jid])
            for jid, want in st.get("wants", {}).items():
                if jid in self.jobs:
                    self.reuse(jid, want)
            newest = {}
            for f in st["files"]:
                jid = self.home(f["name"])[0]
                newest[f["name"]] = self.listed.setdefault(jid, {})[f["name"]] = f
            for f in newest.values():                    # (one that was made anew stands there twice)
                self.bring(f)
            seen += len(st["files"])
            for jid, new in st["jobs"].items():
                if jid not in self.jobs or self.status["jobs"][jid]["status"] in ENDS:
                    continue
                if new.get("begun"):
                    self.began.add(jid)
                state, words = new["status"], str(new.get("message") or "")
                if (state in ENDS or new.get("waits")) and not self.all_here(jid, new, held.get(jid) or []):
                    continue
                if state == "DONE":
                    self.done(jid, new)
                elif state == "FAILED":
                    self.end(jid, "FAILED", words + self.missing_words(jid))
                elif state == "STOPPED" and not self.asked_stop():
                    if self.there("skip_" + jid):
                        self.end(jid, "STOPPED", "Removed from the queue")
                    else:
                        self.end(jid, "STOPPED", words + self.missing_words(jid) if words else qw.stopped_words(self.jobs[jid].get("kind", "")))
                elif state in ("RUNNING", "WAITING"):
                    self.status["jobs"][jid].update(status=state, message=words,
                                                    progress=float(new.get("progress") or 0.0))
            self.write()
            if not self.open_jobs() and (st["over"] or self.keep_there):
                return None
            if st["over"] and not st["files"]:
                if self.asked_stop():
                    return self.end_stopped()
                for jid in self.open_jobs():
                    if jid not in self.lacks:
                        self.end(jid, "FAILED", "The server ended without this job" + self.missing_words(jid))
                if not self.open_jobs():
                    return None
            time.sleep(0.05 if st["files"] else LOOK)

    # -- runs left behind ---------------------------------------------------------------------------------------------

    def leave(self) -> None:
        """The server does not answer and this run is given up here: it is told so at the next contact."""
        note_left(self.left_file, self.note)

    def remember_frames(self, jid, film):
        mark = stamp(film[1])
        if mark:
            self.record(jid, film[1], mark, {os.path.basename(n): f["sha"] for n, f in self.listed[jid].items()
                                             if n.startswith(film[0] + "/") and P.FRAME.fullmatch(os.path.basename(n))})

    def release(self):
        """Read back all jobs together, including jobs already ended when this sender started."""
        sums = {}
        for jid, status in self.status["jobs"].items():
            rows = self.listed.get(jid, {})
            missing = self.not_here(jid)
            if status["status"] == "DONE" and self.jobs[jid]["kind"] == "ANIMATION":
                film = self.film(jid)
                if not film or film[0] + "/" + P.FINGERPRINT not in rows or self.no_pictures(jid, missing):
                    missing.append("the film's pictures")
            if missing:
                self.keep()
                self.end(jid, "FAILED", f"The PC could not verify {os.path.basename(missing[0])}. "
                                        "The render stays on the server" + self.missing_words(jid))
                return
            sums.update({rel: row["sha"] for rel, row in rows.items()})
        said = self.server.ask("POST", f"/runs/{self.note['id']}/received"
                               + ("?all" if self.q.get("server_forget") else ""), sums, wait=1800)
        if said.get("reason"):
            for jid, st in self.status["jobs"].items():
                if st["status"] == "DONE":
                    self.end(jid, "FAILED", said["reason"])
        elif said.get("deleted") is False:
            self.not_deleted()
        elif said.get("older"):
            self.not_deleted(" (the server kept an earlier render with different or unreadable files)")

    def not_deleted(self, reason=NOT_DELETED) -> None:
        """Everything is here, but the server could not delete all of its own copy: said, it goes on trying."""
        for jid, st in self.status["jobs"].items():
            if st["status"] == "DONE":
                self.end(jid, "DONE", st["message"] + reason, st["output"])
        print("The server" + reason, flush=True)

    # -- all of it ----------------------------------------------------------------------------------------------------

    def run(self) -> int:
        try:
            if self.note.get("id") or self.wait_turn():
                self.work()
        except Exception as exc:  # noqa: BLE001 - every job says how it ended
            import traceback
            traceback.print_exc()
            for jid in self.open_jobs():
                self.end(jid, "FAILED", (f"Not finished: {picture_file.words(exc)}" if isinstance(exc, OSError)
                                         else str(exc) or type(exc).__name__) + self.missing_words(jid))
        awake(False)
        what = self.q.get("when_done") or "nothing"
        if what in ("sleep", "shutdown"):
            self.status["ending"] = {"what": what, "at": time.time(), "over": True, "result": "kept on", "why": STAYS_ON}
            if self.q.get("store"):
                try:
                    qs.edit(self.q["store"], lambda d: d.pop("when_done", None))
                except Exception:  # noqa: BLE001
                    pass
        self.status.update(running=False, finished=time.time())
        self.write(tries=300)
        return 0

    def work(self) -> None:
        try:
            if self.refused:
                raise self.refused
            awake(True)
            target = destination(self.server, self.server.ask("GET", "/hello"))
            stop_left(self.server, self.left_file, target)
            if self.note.get("destination", target) != target:
                raise Refused("This render belongs to another server or user")
            if self.note.get("id"):                      # this program was ended before; the run went on without it
                try:
                    self.server.ask("GET", f"/runs/{self.note['id']}?since=0")
                    self.note["started"] = True
                except Gone as exc:
                    if self.note.get("started"):
                        raise Refused("The server does not have this render any more. The frames that are here stay – "
                                      f"{qw.AGAIN} goes on where it stopped") from exc
                    self.note = {}
            if not self.note.get("id") and not self.send(target):
                return
            awake(False)
            self.follow()
            if any(st["status"] == "FAILED" for st in self.status["jobs"].values()):       # for Open log
                print(self.server.ask("GET", f"/runs/{self.note['id']}/log").get("log", ""), flush=True)
            if not self.keep_there:
                self.release()
        except Away:
            self.leave()
            self.end_stopped()
        except Gone as exc:
            for jid in self.open_jobs():
                self.end(jid, "FAILED", str(exc) + self.missing_words(jid))
        except Refused as exc:
            if self.note.get("started"):
                self.leave()
            for jid in self.open_jobs():
                self.end(jid, "FAILED", str(exc) + self.missing_words(jid))


def hello(state: str) -> int:
    """For the app's "Test the connection": one line of JSON, {"error": words} or what the server says it is. A contact as
    any other: runs left behind are stopped."""
    start = time.time()
    try:
        server = Server(read_json(state, {}) or {}, give_up=lambda: time.time() - start > 5.0)
        out = server.ask("GET", "/hello", wait=10)
        try:
            stop_left(server, left_file(state), destination(server, out))
        except (Refused, OSError):
            pass
    except Away:
        out = {"error": "The server does not answer: is it on, and is this PC in the same network?"}
    except Refused as exc:
        out = {"error": str(exc)}
    print(json.dumps(out))
    return 1 if "error" in out else 0


if __name__ == "__main__":
    if len(sys.argv) == 5 and P.is_id(sys.argv[4]):
        sys.exit(Sender(sys.argv[1], sys.argv[2], (int(sys.argv[3]), sys.argv[4])).run())
    if len(sys.argv) != 3:
        sys.exit("sender.py <queue folder> <settings file>")
    sys.exit(hello(sys.argv[2]) if sys.argv[1] == "--hello" else Sender(sys.argv[1], sys.argv[2]).run())
