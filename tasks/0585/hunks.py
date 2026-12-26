"""Task 0585: the conflicted hunks of every re-done merge (hotspots.json) – which lines collided.

    python3 tasks/0585/hunks.py > tasks/0585/hunks.txt
Prints per file the hunks' first changed line on each side, counted, so one-line shared entries
(MIN_LINES_FULL, MIN_CHECKS, a list's last item …) show by name.
"""
import collections, json, re, subprocess
from pathlib import Path

d = json.loads(Path(__file__).with_name("hotspots.json").read_text())
by_merge = collections.defaultdict(list)
for c in d["conflicts"]:
    by_merge[c["merge"]].append(c["file"])
merges = {m["h"][:10]: m for m in d["merges_list"]}
keys = collections.defaultdict(collections.Counter)
sizes = collections.defaultdict(list)
for mh, files in by_merge.items():
    p = subprocess.run(["git", "log", "-1", "--format=%P", mh], capture_output=True, text=True).stdout.split()
    tree = subprocess.run(["git", "merge-tree", "--write-tree", "--no-messages", p[0], p[1]],
                          capture_output=True, text=True).stdout.split("\n")[0]
    for f in files:
        if f.endswith(".png"):
            keys[f]["(binary)"] += 1
            continue
        txt = subprocess.run(["git", "show", f"{tree}:{f}"], capture_output=True, text=True).stdout
        for h in re.finditer(r"^<<<<<<< .*?\n(.*?)^=======\n(.*?)^>>>>>>> .*?$", txt, re.S | re.M):
            ours, theirs = h.group(1).splitlines(), h.group(2).splitlines()
            def key(lines):
                for l in lines:
                    s = l.strip()
                    if s:
                        s = re.sub(r"\d+(\.\d+)*", "N", s)
                        return s[:70]
                return "(empty)"
            keys[f][key(ours) + "  <>  " + key(theirs)] += 1
            sizes[f].append(len(ours) + len(theirs))
for f, c in sorted(keys.items(), key=lambda kv: -sum(kv[1].values())):
    print(f"== {f}: {sum(c.values())} hunks, median {sorted(sizes[f])[len(sizes[f])//2] if sizes[f] else 0} lines")
    for k, n in c.most_common(6):
        print(f"   {n:3} {k}")
