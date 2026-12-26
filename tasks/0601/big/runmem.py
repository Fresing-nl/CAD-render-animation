"""runmem.py <label> <limit GB> <cmd...>: runs cmd, samples the RSS of its whole process tree every 0.5 s,
kills it above the limit, prints seconds + peak (GB) and appends them to runs.jsonl."""
import json, os, subprocess, sys, time
label, limit = sys.argv[1], float(sys.argv[2])
cmd = sys.argv[3:]
HERE = os.path.dirname(os.path.abspath(__file__))

def tree_rss(pid):
    kids, rss = {}, {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            with open(f"/proc/{d}/stat") as fh:
                s = fh.read()
            f = s[s.rindex(")") + 2:].split()
            kids.setdefault(int(f[1]), []).append(int(d))
            rss[int(d)] = int(f[21]) * 4096
        except Exception:
            pass
    tot, todo = 0, [pid]
    while todo:
        p = todo.pop()
        tot += rss.get(p, 0)
        todo += kids.get(p, [])
    return tot

t0 = time.time()
p = subprocess.Popen(cmd, start_new_session=True)
peak, killed = 0, False
while p.poll() is None:
    r = tree_rss(p.pid)
    peak = max(peak, r)
    if r > limit * 2**30:
        os.killpg(p.pid, 9)
        killed = True
        break
    time.sleep(0.5)
p.wait()
out = {"label": label, "seconds": round(time.time() - t0, 1), "peak_gb": round(peak / 2**30, 2), "exit": p.returncode,
       "killed_over_limit": killed}
print("RUNMEM", json.dumps(out), flush=True)
with open(os.path.join(HERE, "runs.jsonl"), "a") as fh:
    fh.write(json.dumps(out) + "\n")
sys.exit(p.returncode or 0)
