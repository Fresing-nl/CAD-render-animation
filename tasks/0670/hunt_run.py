"""Task 0670: runs ``hunt_driver.py`` in the real app (Blender 5.2.3 under xvfb, simulated events) over a list of cases,
starts Blender again after a crash or a hang and records where it died.

    ~/venv/bin/python tasks/0670/hunt_run.py --cases cases.json --out <dir> [--hang 90] [--deny a,b]

Writes <dir>/results.jsonl: one line per case – "ok", "crash" (exit code, the case's last step, the crash log's
first frames), "hang" (no step for --hang s, killed) – plus each step's note and the Python tracebacks the app printed
during the case. Needs the app installed in $BLENDER_USER_RESOURCES (ci_real_app.install).
"""

import argparse
import glob
import json
import os
import re
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


def run_from(cases_path, start, out, steplog, hang, deny, tmp):
    env = dict(os.environ, HUNT_CASES=cases_path, HUNT_START=str(start), HUNT_STEPLOG=steplog, HUNT_DENY=deny,
               TMPDIR=tmp, TEMP=tmp, FRESING_NO_WELCOME="1", PYTHONUNBUFFERED="1")
    log_path = os.path.join(out, f"blender_{start:05d}.log")
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 1800x1200x24", BLENDER, "--app-template", "fresing_render",
           "--enable-event-simulate", "--python", os.path.join(HERE, "hunt_driver.py")]
    t0 = time.time()
    with open(log_path, "w") as log:
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        last = time.time()
        size = os.path.getsize(steplog) if os.path.exists(steplog) else 0
        state = "exit"
        while proc.poll() is None:
            time.sleep(1)
            s = os.path.getsize(steplog) if os.path.exists(steplog) else 0
            if s != size:
                size, last = s, time.time()
            elif time.time() - last > hang:
                state = "hang"
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                break
    return proc.returncode, state, log_path, t0


def read_steps(steplog):
    rows = []
    if os.path.exists(steplog):
        for line in open(steplog, encoding="utf-8", errors="replace"):
            rows.append(line.rstrip("\n").split("\t"))
    return rows


def crash_tail(tmp, since):
    out = []
    for p in glob.glob(os.path.join(tmp, "*.crash.txt")):
        if os.path.getmtime(p) >= since - 1:
            out.append((p, open(p, errors="replace").read()))
    return out


def tracebacks(text):
    """Python tracebacks the app printed, each as its last 6 lines."""
    found = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("Traceback (most recent call last)"):
            j = i + 1
            while j < len(lines) and (lines[j].startswith(" ") or lines[j].startswith("Traceback")):
                j += 1
            found.append("\n".join(lines[i:j + 1][-7:]))
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hang", type=float, default=90)
    ap.add_argument("--deny", default="")
    ap.add_argument("--start", type=int, default=0)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    tmp = os.path.join(args.out, "tmp")
    os.makedirs(tmp, exist_ok=True)
    cases = json.load(open(args.cases))
    steplog = os.path.join(args.out, "steps.tsv")
    results = open(os.path.join(args.out, "results.jsonl"), "a")
    start = args.start
    while start < len(cases):
        before = len(read_steps(steplog))
        code, state, log_path, t0 = run_from(os.path.abspath(args.cases), start, args.out, steplog, args.hang,
                                             args.deny, tmp)
        rows = read_steps(steplog)[before:]
        text = open(log_path, errors="replace").read()
        # split the Blender log by case markers
        chunks = re.split(r"^\[HUNT\] CASE\t", text, flags=re.M)
        tb_of = {}
        for ch in chunks[1:]:
            ci = int(ch.split("\t", 1)[0])
            tb_of[ci] = tracebacks(ch)
        last_case = start
        notes = {}
        ended = set()
        for r in rows:
            if len(r) < 2:
                continue
            kind = r[1]
            if kind == "CASE":
                last_case = int(r[2])
            elif kind == "DONE":
                notes.setdefault(int(r[2]), []).append(f"{r[4]}: {r[5] if len(r) > 5 else ''}")
            elif kind == "ENDCASE":
                ended.add(int(r[2]))
        quit_cases = {int(r[2]) for r in rows if len(r) > 2 and r[1] == "QUIT"}
        for ci in sorted(set(notes) | ended | {last_case}):
            if ci < start:
                continue
            rec = {"case": ci, "id": cases[ci]["id"], "notes": notes.get(ci, []), "tracebacks": tb_of.get(ci, [])}
            if ci in ended:
                rec["result"] = "ok"
            elif ci == last_case and ci in quit_cases and state == "exit" and code == 0:
                rec["result"] = "quit-ok"
            elif ci == last_case:
                rec["result"] = "hang" if state == "hang" else ("crash" if code not in (0, None) else "exit")
                rec["exit"] = code
                rec["last_steps"] = ["\t".join(r[1:]) for r in rows[-6:]]
                rec["crash"] = [(p, t[:4000]) for p, t in crash_tail(tmp, t0)]
                rec["log_tail"] = text[-3000:]
            results.write(json.dumps(rec) + "\n")
            results.flush()
            print(f"[{ci}] {rec['id']}: {rec.get('result', '?')}"
                  + (f" exit={code}" if rec.get("result") not in ("ok",) else "")
                  + (f" tracebacks={len(rec['tracebacks'])}" if rec["tracebacks"] else ""), flush=True)
        if rows and rows[-1][1] == "ALLDONE":
            break
        start = last_case + 1
        for p, _ in crash_tail(tmp, t0):
            os.rename(p, p + f".case{last_case}")
    print("finished", flush=True)


if __name__ == "__main__":
    main()
