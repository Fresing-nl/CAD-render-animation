"""Task 0750: one blind-test run's app side – Blender (bpy module) with a fresh project, answering tool calls on a local
socket. Prototype, never app code.

  ~/venv/bin/python server.py --run r001 --req 11 --tools v1 --out <dir>

Two Unix sockets in /tmp/fr750/s/: ``<run>`` takes the model's calls (through ``frtool``); ``<run>.admin`` is only
for the study's worker (check, pictures, stop). What the model may send on its socket:
  {"cmd": "tools"}                        -> the tool list as an API call would carry it (the Client view's lock on:
                                             only the read tools). The system text and the request are in the
                                             model's prompt, as in an API call
  {"cmd": "call", "tool": t, "args": {}}  -> the tool's answer (the app's own checks first: tool list, schema, lock)
  {"cmd": "answer", "text": "..."}        -> the model's last words to the user; ends the run
Everything is logged to <out>/<run>.calls.jsonl with times.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import select
import socket
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)
SOCKS = "/tmp/fr750/s"


def _listen(path):
    if os.path.exists(path):
        os.unlink(path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(path)
    os.chmod(path, 0o666)
    s.listen(4)
    return s


def _read(conn):
    buf = b""
    while not buf.endswith(b"\n"):
        chunk = conn.recv(65536)
        if not chunk:
            break
        buf += chunk
    return json.loads(buf.decode("utf-8") or "{}")


def _send(conn, obj):
    conn.sendall((json.dumps(obj, default=str) + "\n").encode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--req", type=int, required=True)
    ap.add_argument("--tools", default="v1")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(SOCKS, exist_ok=True)
    os.makedirs(a.out, exist_ok=True)
    import bpy
    import helper as H
    import asks as R
    T = importlib.import_module("tools_" + a.tools)
    H.use_tools(T)
    req = R.BY_ID[a.req]
    t0 = time.time()
    sc = H.fresh_project(bpy, req["model"], client_view=False)
    if req.get("setup"):
        req["setup"](bpy, sc)
    if req.get("client_view"):
        from fresing_render.blender import workspaces
        workspaces.switch(sc, "client")
        assert workspaces.locked(sc)
    h = H.Helper(bpy, sc)
    log = open(os.path.join(a.out, a.run + ".calls.jsonl"), "w")
    ready_s = round(time.time() - t0, 1)
    agent = _listen(os.path.join(SOCKS, a.run))
    admin = _listen(os.path.join(SOCKS, a.run + ".admin"))
    print(f"READY {a.run} req {a.req} {ready_s} s", flush=True)
    answer, started = None, None
    while True:
        r, _, _ = select.select([agent, admin], [], [], 1.0)
        for srv in r:
            conn, _ = srv.accept()
            try:
                msg = _read(conn)
                if srv is admin:
                    if msg.get("cmd") == "finish":
                        out = finish(bpy, sc, h, req, a, answer, started)
                        _send(conn, out)
                        conn.close()
                        return
                    _send(conn, {"error": "unknown"})
                    continue
                cmd = msg.get("cmd")
                now = time.time()
                if cmd == "tools":
                    started = started or now
                    lock = h.locked()
                    out = {"instructions": T.SYSTEM, "tools": [{k: t[k] for k in ("name", "description", "input_schema")}
                                     for t in T.for_api(lock_on=lock)]}
                elif cmd == "call":
                    if answer is not None:
                        out = {"error": "the run has ended (answer given)"}
                    else:
                        out = h.call(str(msg.get("tool", "")), msg.get("args") or {})
                elif cmd == "answer":
                    answer = str(msg.get("text", ""))
                    out = {"ok": "your answer is shown to the user; the run has ended"}
                else:
                    out = {"error": "commands: start, call, answer"}
                log.write(json.dumps({"t": round(now - (started or now), 2), "msg": msg, "out": out},
                                     default=str) + "\n")
                log.flush()
                _send(conn, out)
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                try:
                    _send(conn, {"error": f"server: {e}"})
                except Exception:  # noqa: BLE001
                    pass
            finally:
                try:
                    conn.close()
                except Exception:  # noqa: BLE001
                    pass


def finish(bpy, sc, h, req, a, answer, started):
    import helper as H
    res = {"run": a.run, "req": req["id"], "tools": a.tools, "answer": answer,
           "calls": len(h.log), "steps": len(h.steps), "refused_calls": sum(1 for c in h.log if c["error"]),
           "log": h.log, "seconds": round(time.time() - started, 1) if started else None}
    try:                                   # the project as the model left it, for checking again later
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, a.run + ".blend"), compress=True, copy=True)
        res["steps_log"] = h.steps
    except Exception as e:  # noqa: BLE001
        res["save_error"] = str(e)
    try:
        v, note = req["check"](sc, h, answer or "")
    except Exception as e:  # noqa: BLE001
        v, note = "wrong", f"check failed: {e}"
        traceback.print_exc()
    if answer is None and v == "right" and not h.steps:
        note += " (no answer given)"
    res["verdict"], res["note"] = v, note
    # the picture the check also looks at: the end pose whole, and the user's camera when there is one
    try:
        if sc.fresing.anim_baked:
            sc.frame_set(sc.frame_end)
        res["pic"] = a.run + ".png"
        H.check_view(bpy, sc, os.path.join(a.out, res["pic"]), size=(480, 270))
        if sc.camera is not None:
            res["cam_pic"] = a.run + ".cam.png"
            H.picture(bpy, sc, os.path.join(a.out, res["cam_pic"]), size=(480, 270))
    except Exception as e:  # noqa: BLE001
        res["pic_error"] = str(e)
    json.dump(res, open(os.path.join(a.out, a.run + ".json"), "w"), indent=1, default=str)
    return {"verdict": v, "note": note}


if __name__ == "__main__":
    main()
