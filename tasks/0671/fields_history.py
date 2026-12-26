"""Task 0671: what changed in tests/data/compat/fields.json since task 0416a made it – per commit on main's first-parent
line: fields / keys added, removed, kinds changed, enum numbers changed, defaults changed, types changed.

    python3 tasks/0671/fields_history.py    # table on stdout, JSON in tasks/0671/fields_history.json

The point: every "number", "default", "type" or "removed choice" line would need a chain step after the baseline
(CLAUDE.md section 6); "added" lines cost nothing.
"""

from __future__ import annotations

import json
import math
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIST = "tests/data/compat/fields.json"


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def at(commit):
    try:
        return json.loads(git("show", f"{commit}:{LIST}"))
    except subprocess.CalledProcessError:
        return {"fields": {}, "keys": {}}


def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(float(a), float(b), rel_tol=1e-6, abs_tol=1e-9)
        except (TypeError, ValueError):
            return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def diff(old, new):
    out = {"added": [], "removed_choice": [], "removed_other": [], "numbers": [], "items_removed": [],
           "defaults": [], "types": [], "kinds": [], "keys_added": 0, "keys_removed": [], "key_kinds": []}
    of, nf = old.get("fields", {}), new.get("fields", {})
    for n, r in nf.items():
        o = of.get(n)
        if o is None:
            out["added"].append(n)
            continue
        if o.get("kind") != r.get("kind"):
            out["kinds"].append(f"{n}: {o.get('kind')} -> {r.get('kind')}")
        if o.get("type") != r.get("type"):
            out["types"].append(f"{n}: {o.get('type')} -> {r.get('type')}")
        oi, ni = o.get("items"), r.get("items")
        if isinstance(oi, dict) and isinstance(ni, dict):
            for it, num in oi.items():
                if it not in ni:
                    out["items_removed"].append(f"{n}.{it}")
                elif ni[it] != num:
                    out["numbers"].append(f"{n}.{it}: {num} -> {ni[it]}")
        if ("default" in o or "default" in r) and not same(o.get("default"), r.get("default")):
            out["defaults"].append(f"{n}: {o.get('default')!r} -> {r.get('default')!r} ({r.get('kind')})")
    for n, o in of.items():
        if n not in nf:
            (out["removed_choice"] if o.get("kind") == "choice" else out["removed_other"]).append(n)
    ok, nk = old.get("keys", {}), new.get("keys", {})
    out["keys_added"] = len([k for k in nk if k not in ok])
    out["keys_removed"] = [k for k in ok if k not in nk and ok[k].get("kind") == "choice"]
    out["key_kinds"] = [f"{k}: {ok[k].get('kind')} -> {nk[k].get('kind')}" for k in nk
                        if k in ok and ok[k].get("kind") != nk[k].get("kind")]
    return out


def main():
    # every non-merge commit that changed the list, against its own parent (a task's re-record is in its own commits)
    log = git("log", "--no-merges", "--topo-order", "--format=%H %ad %s", "--date=format:%d %b %H:%M",
              "origin/main", "--", LIST)
    commits = [l.split(" ", 1) for l in log.strip().splitlines()][::-1]
    rows = []
    for h, rest in commits:
        d = diff(at(h + "^"), at(h))
        d["commit"], d["what"] = h[:10], rest[:90]
        rows.append(d)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fields_history.json"), "w",
              encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    tot = {k: 0 for k in ("added", "removed_choice", "removed_other", "numbers", "items_removed", "defaults", "types",
                          "kinds")}
    step_commits = 0
    for r in rows[1:]:
        step = r["numbers"] or r["items_removed"] or r["types"] or r["removed_choice"] or \
            [x for x in r["defaults"] if x.endswith("(choice)")]
        step_commits += bool(step)
        for k in tot:
            tot[k] += len(r[k])
        if step or r["kinds"]:
            print(f"{r['commit']} {r['what']}")
            for k in ("numbers", "items_removed", "types", "removed_choice", "defaults", "kinds"):
                for x in r[k][:6]:
                    print(f"     {k:14} {x}")
                if len(r[k]) > 6:
                    print(f"     {k:14} … {len(r[k]) - 6} more")
    print(f"\n{len(rows)} commits on main changed the list (first {rows[0]['commit']} {rows[0]['what'][:60]})")
    print(f"after the first: {tot}")
    print(f"commits that would have needed a chain step after a baseline: {step_commits} of {len(rows) - 1}")
    first = rows[0]
    print(f"first list: {len(first['added'])} fields")


if __name__ == "__main__":
    main()
