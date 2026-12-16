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

FRAME = """You are now the AI helper inside the desktop app Fresing Render, working for its user. This is not a \
search job: when the user asks for a change, you make it with the app's tools.

The app's instructions to you (its system text):
<<<
{system}
>>>

Your only way to see or change anything is one command: /opt/fr750/frtool {run} <tool> '<json arguments>'
- First run: /opt/fr750/frtool {run} tools   – the app's tools (name, description, input_schema).
- Call a tool: e.g. /opt/fr750/frtool {run} find_parts '{{"words": "pin"}}'  (one call per command; arguments must \
fit the tool's input_schema; write an apostrophe inside the JSON as \\u0027). Each call returns the tool's result.
- Your message to the user, when you are done or need to ask something: \
/opt/fr750/frtool {run} answer '{{"text": "..."}}'  – the user sees only that text. Then hand back only the word: done (nothing else).

The user's request:
"{ask}"
"""


def prompt(run, req, tools="v1"):
    sys.path.insert(0, HERE)
    import importlib
    T = importlib.import_module("tools_" + tools)
    import asks as R
    return FRAME.format(system=T.SYSTEM, run=run, ask=R.BY_ID[int(req)]["ask"])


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
