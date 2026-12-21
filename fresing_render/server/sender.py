"""On the work PC, in place of queue_runner.py (PROTOTYPE, study 0789): the same queue folder in, the same status.json,
done_<job>.json, stop files and PC queue out – so the panel, Stop, resume and "keeps going when the app is closed" are
the app's own. It needs no Blender and no graphics card: Blender's own Python runs it.

    python sender.py <queue folder> <server.json>        server.json: {"address": "http://…:8789", "key": "…"}

What it does: reads queue.json, sends the parts of the projects and their outside files the server does not have,
starts the run, brings every finished frame back at once into the folder it would have been rendered into, and takes
the run off the server when everything is here. It can be ended and started again on the same folder at any moment."""

from __future__ import annotations

import glob
import hashlib
import http.client
import json
import os
import shutil
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
import parts as P                                    # noqa: E402
import queue_store as qs                             # noqa: E402

LOOK = float(os.environ.get("FRESING_SENDER_LOOK", "1.0"))        # s between two looks at the server


class Refused(RuntimeError):
    """The server answered and said no: trying again does not help."""


class Server:
    def __init__(self, conf: dict, away=lambda words: None, give_up=lambda: False):
        self.url = urllib.parse.urlsplit(conf["address"])
        self.key, self.away, self.give_up = conf["key"], away, give_up
        self.con = None
        self.sent = self.got = 0

    def once(self, method: str, path: str, body: bytes = b""):
        if self.con is None:
            kind = http.client.HTTPSConnection if self.url.scheme == "https" else http.client.HTTPConnection
            self.con = kind(self.url.hostname, self.url.port, timeout=60)
        self.con.request(method, path, body, {"Authorization": "Bearer " + self.key})
        r = self.con.getresponse()
        data = r.read()
        self.sent += len(body)
        self.got += len(data)
        return r.status, r.getheader("X-Sha"), data

    def ask(self, method: str, path: str, body: bytes = b"", ok=(200,)):
        """Until the server answers: a server that is off, or a line that is gone, is waited for."""
        since, wait = 0.0, 0.5
        while True:
            try:
                code, sha, data = self.once(method, path, body)
                if code in ok:
                    if sha and hashlib.sha256(data).hexdigest() != sha:
                        raise OSError("the file arrived damaged")
                    if since:
                        self.away("")
                    return code, data
                try:
                    why = json.loads(data).get("error", "")
                except ValueError:
                    why = ""
                if code != 500:
                    raise Refused(f"The server refused: {why or code}")
                raise OSError(why)
            except (OSError, http.client.HTTPException):
                if self.con is not None:
                    self.con.close()
                self.con = None
                since = since or time.time()
                self.away(f"The server does not answer since {time.strftime('%H:%M', time.localtime(since))} – trying "
                          "again; what is here stays")
                if self.give_up():
                    raise Refused("Stopped while the server did not answer") from None
                time.sleep(wait)
                wait = min(10.0, wait * 1.5)

    def json(self, method: str, path: str, data=None):
        body = b"" if data is None else json.dumps(data).encode()
        return json.loads(self.ask(method, path, body)[1])


class Sender:
    def __init__(self, qdir: str, conf: dict):
        self.qdir = qdir
        with open(os.path.join(qdir, "queue.json"), encoding="utf-8") as fh:
            self.q = json.load(fh)
        self.note = os.path.join(qdir, "server_run.json")
        import platform
        self.status = {"pid": os.getpid(), "host": platform.node(), "running": True, "started": time.time(),
                       "server": conf["address"], "jobs": {}}
        for j in self.q["jobs"]:
            self.status["jobs"][j["id"]] = {"status": "WAITING", "progress": 0.0, "message": "Waiting", "output": ""}
        self.server = Server(conf, self.away, self.asked_stop)
        self.speed: dict = {}

    # -- the queue folder, as queue_runner.py writes it ----------------------------------------------------------

    def asked_stop(self) -> bool:
        return os.path.exists(os.path.join(self.qdir, "stop"))

    def write(self) -> None:
        tmp = os.path.join(self.qdir, "status.json.tmp")
        for _ in range(25):
            try:
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(self.status, fh, indent=1)
                os.replace(tmp, os.path.join(self.qdir, "status.json"))
                return
            except OSError:
                time.sleep(0.2)

    def say(self, words: str, pct: float | None = None) -> None:
        for st in self.status["jobs"].values():
            if st["status"] in ("WAITING", "RUNNING"):
                st["message"] = words
                if pct is not None:
                    st["progress"] = round(pct, 1)
        self.write()

    def away(self, words: str) -> None:
        if words:
            self.say(words)
        print(words or "The server answers again", flush=True)

    def to_store(self, jid: str) -> None:
        if self.q.get("store"):
            st = self.status["jobs"][jid]
            try:
                qs.edit(self.q["store"], lambda d: qs.update(d, jid, status=st["status"], message=st["message"],
                                                             output=st["output"], progress=st["progress"]))
            except Exception as exc:  # noqa: BLE001 - the app reads status.json too
                print("the PC queue could not be written:", exc, flush=True)

    # -- there ---------------------------------------------------------------------------------------------------

    def gather(self) -> tuple[dict, dict]:
        """The manifest, and where each part is: {sha: (file, start, length)}."""
        files, where, by_blend, outside = [], {}, {}, {}

        def add(path: str, to: str) -> str:
            ps = P.parts(path)
            for h, at, n in ps:
                where.setdefault(h, (path, at, n))
            files.append({"to": to, "size": os.path.getsize(path), "parts": [h for h, _a, _n in ps]})
            return to

        jobs = []
        for j in self.q["jobs"]:
            blend = j.get("blend") or self.q.get("blend") or ""
            if not os.path.isfile(blend):
                raise Refused(f"The queue's copy of '{j.get('name') or 'the project'}' is gone: open the project and "
                              "add the job again")
            if blend not in by_blend:
                n = len(by_blend)
                by_blend[blend] = add(blend, f"projects/{n}/{P.safe_name(os.path.basename(blend)) or 'project.blend'}")
                try:
                    with open(blend + ".outside.json", encoding="utf-8") as fh:
                        rows = json.load(fh)
                except OSError:
                    raise Refused("This copy of the project was made without its list of outside files: open the "
                                  "project and add the job again") from None
                for row in rows:                  # {"as": the path as the project says it, "full": where it is, "with": []}
                    if row["as"] in outside or not os.path.isfile(row["full"]):
                        continue
                    k = len(outside)
                    outside[row["as"]] = add(row["full"], f"files/{k}/{P.safe_name(os.path.basename(row['full']))}")
                    for more in row.get("with", ()):
                        add(more, f"files/{k}/{P.safe_name(os.path.basename(more))}")
            if j["kind"] == "ANIMATION":          # frames this PC has already (rendered here, or brought back before)
                for folder in glob.glob(os.path.join(glob.escape(j["out_dir"]), f"*_{j['id']}")):
                    if os.path.isfile(os.path.join(folder, "fingerprint.txt")):
                        for name in sorted(os.listdir(folder)):
                            if name == "fingerprint.txt" or (name.startswith("frame_") and name.endswith(".png")
                                                             and name[6:-4].isdigit()):
                                add(os.path.join(folder, name), f"out/{j['id']}/{os.path.basename(folder)}/{name}")
            jobs.append({k: j.get(k) for k in ("id", "kind", "shot", "animation", "camera", "quality", "watermark",
                                               "scheme", "piece", "instructions", "scale")}
                        | {"blend": by_blend[blend], "customer": bool(j.get("finished_dir"))})
        jobs = [{k: v for k, v in j.items() if v is not None} for j in jobs]
        return {"protocol": P.PROTOCOL, "app": self.q.get("app", ""), "blender": self.q.get("blender", ""),
                "files": files, "jobs": jobs, "outside": outside}, where

    def send(self) -> str:
        t0 = time.time()
        self.say("Reading the project for the server")
        m, where = self.gather()
        m["id"] = time.strftime("%Y%m%d-%H%M%S-") + os.urandom(4).hex()
        t1 = time.time()
        need = self.server.json("POST", "/missing", sorted(where))
        total = sum(where[h][2] for h in need) or 1
        done = 0
        for h in need:
            if self.asked_stop():
                raise Refused("Stopped (start the queue again to continue)")
            path, at, n = where[h]
            with open(path, "rb") as fh:
                fh.seek(at)
                data = fh.read(n)
            self.server.ask("PUT", "/part/" + h, P.pack(data))
            done += n
            self.say(f"Sending the project: {done / 1e6:.0f} of {total / 1e6:.0f} MB")
        self.server.json("POST", "/runs", m)
        all_bytes = sum(f["size"] for f in m["files"])
        self.speed = {"read_s": round(t1 - t0, 2), "send_s": round(time.time() - t1, 2), "files": len(m["files"]),
                      "bytes": all_bytes, "new_bytes": done, "sent_bytes": self.server.sent}
        with open(self.note, "w", encoding="utf-8") as fh:
            json.dump({"id": m["id"], "sent": self.speed}, fh)
        print("sent:", json.dumps(self.speed), flush=True)
        return m["id"]

    # -- and back ------------------------------------------------------------------------------------------------

    def home(self, rel: str) -> str:
        """Where a file of the server belongs here: out/<job>/… in the job's folder, fin/<job>/… in the customer's."""
        top, jid, *rest = rel.split("/")
        job = next(j for j in self.q["jobs"] if j["id"] == jid)
        base = job["out_dir"] if top == "out" else (job.get("finished_dir") or job["out_dir"])
        if not rest or any(x != P.safe_name(x) for x in rest):       # the server is not trusted with paths either
            raise Refused("The server sent a file name this PC does not take")
        return os.path.join(base, *rest)

    def fetch(self, rid: str, rel: str) -> None:
        to = self.home(rel)
        data = self.server.ask("GET", f"/runs/{rid}/file/{urllib.parse.quote(rel)}")[1]
        if os.path.basename(to) == "fingerprint.txt" and os.path.isfile(to):
            with open(to, "rb") as fh:
                if fh.read().strip() != data.strip():     # the film changed: its old frames go, as on this PC
                    for old in glob.glob(os.path.join(glob.escape(os.path.dirname(to)), "frame_*.png")):
                        os.remove(old)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to + ".coming", "wb") as fh:
            fh.write(data)
        os.replace(to + ".coming", to)

    def follow(self, rid: str) -> None:
        seen, epoch, told = 0, "", set()
        while True:
            for name in ("stop_now", "stop"):
                if name not in told and os.path.exists(os.path.join(self.qdir, name)):
                    self.server.ask("POST", f"/runs/{rid}/{name}")
                    told.add(name)
            for j in self.q["jobs"]:
                for pre in ("stop_", "skip_"):
                    if pre + j["id"] not in told and os.path.exists(os.path.join(self.qdir, pre + j["id"])):
                        self.server.ask("POST", f"/runs/{rid}/stop/{j['id']}")
                        told.add(pre + j["id"])
            code, data = self.server.ask("GET", f"/runs/{rid}?since={seen}", ok=(200, 404))
            if code == 404:
                raise Refused("The server does not have this run any more: start the queue again (frames that are here "
                              "stay)")
            st = json.loads(data)
            if st["epoch"] != epoch:              # the server was started again: its list starts again
                first, epoch, seen = not epoch, st["epoch"], 0
                if not first:
                    continue
            for rel in st["files"]:
                self.fetch(rid, rel)
                seen += 1
            for jid, new in st["jobs"].items():
                old = self.status["jobs"][jid]
                if old["status"] in ("DONE", "FAILED", "STOPPED"):
                    continue
                if new["status"] == "DONE":
                    out = new.get("output") or ""
                    new = dict(new, output=self.home(out) if out else "")
                    job = next(j for j in self.q["jobs"] if j["id"] == jid)
                    if job.get("also_dir") and job.get("kind") != "TEST" and os.path.isfile(new["output"]):
                        try:
                            os.makedirs(job["also_dir"], exist_ok=True)
                            shutil.copy2(new["output"], job["also_dir"])
                            new["message"] += " (and a copy)"
                        except OSError as exc:
                            new["message"] += f" (the copy failed: {exc})"
                    with open(os.path.join(self.qdir, f"done_{jid}.json"), "w", encoding="utf-8") as fh:
                        json.dump({"output": new["output"], "message": new["message"]}, fh)
                self.status["jobs"][jid] = {k: new.get(k, "") for k in ("status", "progress", "message", "output")}
                if new["status"] in ("DONE", "FAILED", "STOPPED"):
                    self.to_store(jid)
            self.write()
            if st["over"] and not st["files"]:
                return
            time.sleep(LOOK)

    def run(self) -> int:
        self.write()
        try:
            try:
                with open(self.note, encoding="utf-8") as fh:
                    rid = json.load(fh)["id"]     # this sender was ended before: the run went on without it
            except (OSError, ValueError, KeyError):
                rid = self.send()
            self.follow(rid)
            self.server.ask("DELETE", f"/runs/{rid}" + ("?all" if self.q.get("server_forget") else ""), ok=(200, 404))
        except Refused as exc:
            stopped = self.asked_stop()
            for jid, st in self.status["jobs"].items():
                if st["status"] in ("WAITING", "RUNNING"):
                    st.update(status="STOPPED" if stopped else "FAILED", progress=0.0,
                              message="Stopped (start the queue again to continue)" if stopped else str(exc))
                    self.to_store(jid)
            print(exc, flush=True)
        self.status["running"] = False
        self.status["finished"] = time.time()
        self.write()
        return 0


if __name__ == "__main__":
    with open(sys.argv[2], encoding="utf-8") as _fh:
        sys.exit(Sender(sys.argv[1], json.load(_fh)).run())
