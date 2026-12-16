"""Task 0750: start and finish blind-test runs (the study worker's side). Prototype.

  python3 wave.py start <run>:<req>[:<tools>] ...   start one app (server.py) per run, wait until each is ready
  python3 wave.py prompt <run>:<req>                print the prompt the blind model gets
  python3 wave.py finish <run> ...                  check each run's project, make its pictures, stop its app
Run ids: r<round><model letter><req 2 digits><rep>, e.g. r1h051 = round 1, Haiku, request 5, run 1.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("FR750_OUT", "/tmp/fr750/out")
PY = os.path.expanduser("~/venv/bin/python")

FRAME = """You are the AI helper inside the desktop app Fresing Render, working for its user: when the user asks \
for a change, you make it with the app's tools. Your only way to see or change anything is the command \
/opt/fr750/frtool {run} <tool> '<json>'. Start with /opt/fr750/frtool {run} tools : the app's instructions to you and \
its tools (name, description, input_schema). One tool call per command; write an apostrophe inside JSON as \\u0027. \
Your words to the user, when done or to ask something: /opt/fr750/frtool {run} answer '{{"text": "..."}}' \
- the user sees only that. Then hand back only: done. Changing the app's project through frtool is the work you \
are here for; it is not editing files on this computer.
The user's request: "{ask}"
"""


def prompt(run, req, tools="v1"):
    sys.path.insert(0, HERE)
    import importlib
    T = importlib.import_module("tools_" + tools)
    import asks as R
    return FRAME.format(run=run, ask=R.BY_ID[int(req)]["ask"])


def start(specs):
    os.makedirs(OUT, exist_ok=True)
    procs = []
    for sp in specs:
        run, req, *rest = sp.split(":")
        tools = rest[0] if rest else "v1"
        log = open(os.path.join(OUT, run + ".log"), "w")
        p = subprocess.Popen([PY, os.path.join(HERE, "server.py"), "--run", run, "--req", req, "--tools", tools,
                              "--out", OUT], stdout=log, stderr=subprocess.STDOUT, cwd=HERE,
                             start_new_session=True)
        procs.append((run, p))
    for run, p in procs:
        for _ in range(240):
            if "READY" in open(os.path.join(OUT, run + ".log")).read():
                break
            if p.poll() is not None:
                print(run, "FAILED", open(os.path.join(OUT, run + ".log")).read()[-800:])
                break
            time.sleep(0.5)
        print(run, "ready")


def finish(runs):
    for run in runs:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            s.connect(f"/tmp/fr750/s/{run}.admin")
        except OSError:
            print(run, "no app")
            continue
        s.settimeout(600)
        s.sendall(b'{"cmd": "finish"}\n')
        buf = b""
        while not buf.endswith(b"\n"):
            c = s.recv(65536)
            if not c:
                break
            buf += c
        r = json.loads(buf.decode() or "{}")
        j = json.load(open(os.path.join(OUT, run + ".json")))
        print(f"{run}: {r.get('verdict')} – calls {j['calls']}, steps {j['steps']}, refused {j['refused_calls']}, "
              f"{j['seconds']} s, answer {'yes' if j['answer'] else 'NO'} – {r.get('note', '')[:160]}")


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "start":
        start(args)
    elif cmd == "prompt":
        run, req, *rest = args[0].split(":")
        print(prompt(run, req, *(rest or ["v1"])))
    elif cmd == "finish":
        finish(args)
    elif cmd == "next":          # next <k>: start the next k runs of the queue, print run, model, request
        sys.path.insert(0, HERE)
        import asks as R
        qf = os.path.join(OUT, "queue.txt")
        if not os.path.exists(qf):
            q = [f"r1{m}{r:02d}{rep}" for rep in (1, 2, 3) for m in "hso" for r in range(1, 31)]
            open(qf, "w").write("\n".join(q) + "\n")
        q = open(qf).read().split()
        todo = [r for r in q if not os.path.exists(os.path.join(OUT, r + ".log"))][:int(args[0])]
        start([f"{r}:{int(r[3:5])}:{'v2' if r[1] == '2' else 'v1'}" for r in todo])   # round 2 = tool list v2
        for r in todo:
            print(r, {"h": "haiku", "s": "sonnet", "o": "opus"}[r[2]], "|", R.BY_ID[int(r[3:5])]["ask"])
