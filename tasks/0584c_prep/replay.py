"""Prep 0584c: replay real merges through tools/stamps.py (branch prep/0584c-version-at-merge).

For each release v0.2.N: R = the commit that raised the manifest to N (the session's "merge main + version + stamps"),
M = main as it merged. In a worktree at R: ``to_next`` turns the session's own numbers back into "next" and its
CHANGELOG section into changes/<task>.md; then ``stamp`` writes N again. The tree should come out as R's: every
difference is a place where the tool and the session's hand disagree.

    python3 tasks/0584c_prep/replay.py --from 480 --to 523 > tasks/0584c_prep/replay.txt
"""
import argparse, datetime as dt, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stamps as S  # noqa: E402

def git(*a, cwd=ROOT, check=True):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr)
    return r.stdout

def land_commit(v):
    tag = git("rev-list", "-n1", f"v{v}").strip()
    for c in git("log", "--format=%H", tag, "--", S.MANIFEST).split()[:3]:
        if S.version_of(S.show(c, S.MANIFEST)) == v and S.version_of(S.show(f"{c}^", S.MANIFEST)) != v:
            return c
    return ""

def main_of(r, v):
    """Main as the session merged it: the previous release's commit (every task merges after the one before it; a
    'no version' merge between them brings no stamps). Returns (main, branch head before the land)."""
    n = int(v.split(".")[2])
    for k in range(n - 1, n - 6, -1):
        prev = git("rev-list", "-n1", f"v0.2.{k}", check=False).strip()
        if prev and subprocess.run(["git", "merge-base", "--is-ancestor", prev, r], cwd=ROOT).returncode == 0:
            return prev, ""
    return "", ""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--from", dest="a", type=int, default=480)
    ap.add_argument("--to", dest="b", type=int, default=523); ap.add_argument("--wt", default="/tmp/claude-0/s/298089576685/scratchpad/rp")
    a = ap.parse_args()
    if not os.path.isdir(a.wt):
        git("worktree", "add", "-q", "--detach", a.wt, "HEAD")
    tot = {"same": 0, "diff": 0, "skip": 0}
    for n in range(a.a, a.b + 1):
        v = f"0.2.{n}"
        if not git("tag", "-l", f"v{v}").strip():
            continue
        r = land_commit(v)
        m, b = main_of(r, v) if r else ("", "")
        if not m:
            print(f"{v}: skipped (no merge of main found next to the version commit)"); tot["skip"] += 1; continue
        git("checkout", "-q", "-f", "--detach", r, cwd=a.wt); git("clean", "-fdq", cwd=a.wt)
        cl = S._read(a.wt, S.CHANGELOG)
        h = re.search(rf"(?m)^## {re.escape(v)} – ([^–]+?) – (.*)$", cl)
        task = (re.search(r"\(tasks? (\d{4}[a-z0-9]*)", h.group(2)) or re.search(r"(\d{4}[a-z]?\d?)", h.group(2)) or [None, "0000"])[1] if h else "0000"
        try:
            day = dt.datetime.strptime(h.group(1).strip(), "%d %b %Y").date()
        except Exception:
            day = dt.date(2026, 12, 1)
        since_v = S.fork_version(r, m, cwd=ROOT)
        before = S.next_problems(a.wt)
        try:
            tn = S.to_next(a.wt, m, since_v, task, cwd=ROOT)
        except ValueError as exc:
            print(f"{v} task {task}: to_next refused – {exc}"); tot["skip"] += 1; continue
        # workers never write a tour set's changed=: put main's value back (or take the keyword out), so the land step
        # has to find the changed sets from their fingerprints
        base = S.ref_stamps(m)
        erased = 0
        for st in [x for x in S.all_stamps(a.wt) if x.call == "tour_set" and x.word == "changed" and x.value == S.NEXT]:
            src = S._read(a.wt, st.path)
            old = base.get((st.call, st.ident, st.word))
            if old is not None:
                src = S.set_values(src, [(next(x for x in S.find_stamps(src, st.path, S._constants(S._read(a.wt, S.TOUR_PY)))
                                               if (x.call, x.ident, x.word) == (st.call, st.ident, st.word)), old)])
            else:
                lines = src.split("\n")
                lines[st.lineno - 1] = re.sub(r',\s*changed="next"', "", lines[st.lineno - 1], count=1)
                src = "\n".join(lines)
            S._write(a.wt, st.path, src)
            erased += 1
        nexts = len(S.next_problems(a.wt))
        landed = S.stamp(a.wt, v, since_v=since_v, main_ref=m, today=day, cwd=ROOT)
        diff = [f for f in git("status", "--porcelain", cwd=a.wt).splitlines()]
        files = [d[3:] for d in diff]
        code = [f for f in files if f != S.CHANGELOG]
        clnote = ""
        if S.CHANGELOG in files:
            d = git("diff", "-U0", "--", S.CHANGELOG, cwd=a.wt)
            ch = [ln for ln in d.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
            clnote = " CHANGELOG: " + " | ".join(x[:110] for x in ch[:2])
        detail = ""
        for f in code[:4]:
            d = git("diff", "-U0", "--", f, cwd=a.wt)
            ch = [ln.strip()[:120] for ln in d.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
            detail += f"\n    {f}: " + " / ".join(ch[:4])
        ok = not files
        tot["same" if ok else "diff"] += 1
        print(f"{v} task {task}: {tn['stamps']} own stamps -> next ({erased} set changed= erased), sets found "
              f"{','.join(landed.sets) or '-'}, back: {'SAME tree' if ok else str(len(files)) + ' file(s) differ'}"
              f"{clnote}{detail}")
    print(f"\n{tot}")

main()
