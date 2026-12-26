"""0829c: did a merge since 0.2.592 lose lines? For every merge commit on main's history: the lines each parent added
since the merge base (code, tests, guide, data; not documents of tasks) that are in the parent's file but not in the
merged file, although the other parent did not take them out. Prints the merges with such lines."""
import collections, subprocess, sys
ROOT = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, errors="replace").stdout
SKIP = ("tasks/", "TASKS.md", "CHANGELOG.md", "changes/", "tools/ci_times.json", "tools/ci_layout_times.json", "tests/data/tour_versions.json")
def show(sha, p):
    return collections.Counter(l.strip() for l in git("show", f"{sha}:{p}").splitlines() if len(l.strip()) > 12)
merges = git("rev-list", "--merges", "--reverse", sys.argv[1]).split()
print(len(merges), "merges")
n = 0
for m in merges:
    ps = git("rev-parse", m + "^1", m + "^2").split()
    base = git("merge-base", *ps).strip()
    if not base:
        print("no base", m); continue
    ch = [set(git("diff", "--name-only", "--no-renames", base, p).splitlines()) for p in ps]
    both = {f for f in ch[0] & ch[1] if not f.startswith(SKIP) and f.endswith((".py", ".md", ".json", ".yml", ".sh", ".ps1", ".js"))}
    # and files only one side changed must equal that side
    for i in (0, 1):
        for f in ch[i] - ch[1 - i]:
            if f.startswith(SKIP): continue
            a, b = git("rev-parse", "-q", "--verify", f"{ps[i]}:{f}").strip(), git("rev-parse", "-q", "--verify", f"{m}:{f}").strip()
            if a != b:
                lost = show(ps[i], f) - show(base, f) - show(m, f)
                if lost:
                    n += 1; print(m[:9], git("log", "-1", "--format=%s", m).strip()[:60], "| one side only:", f, sum(lost.values()), list(lost)[:3])
    for f in sorted(both):
        b, o, t, r = show(base, f), show(ps[0], f), show(ps[1], f), show(m, f)
        for who, s, other in (("ours", o, t), ("theirs", t, o)):
            lost = {l: c for l, c in (s - b - r).items() if not (l in b)}
            if lost:
                n += 1; print(m[:9], git("log", "-1", "--format=%s", m).strip()[:60], "|", who, f, sum(lost.values()), [x[:90] for x in list(lost)[:3]])
print(n, "places")
