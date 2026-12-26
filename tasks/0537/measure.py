"""Task 0537: measure today's user guide (findings only – changes nothing in the app or the guide).

    ~/venv/bin/python tasks/0537/measure.py [--json out.json]

Reads docs/USER-GUIDE.md, docs/img/, fresing_render/core/functions.py, CHANGELOG.md and the git history (needs the
full history: `git fetch --unshallow origin main`). Prints one block of numbers; --json writes them for the report.
The open time in a browser is measured by tasks/0537/open_time.js (Node + Playwright).
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GUIDE = os.path.join(ROOT, "docs", "USER-GUIDE.md")
sys.path.insert(0, ROOT)


def sections(text: str) -> list[dict]:
    """Every heading with its anchor (the line above), level, line range, words and pictures."""
    lines = text.split("\n")
    heads = []
    in_comment = False
    for i, ln in enumerate(lines):
        if "<!--" in ln and "-->" not in ln:
            in_comment = True
        if in_comment:
            if "-->" in ln:
                in_comment = False
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            anchor = ""
            j = i - 1
            while j >= 0 and not lines[j].strip():
                j -= 1
            a = re.match(r'\s*<a id="([^"]+)"></a>\s*$', lines[j]) if j >= 0 else None
            if a:
                anchor = a.group(1)
            heads.append({"line": i + 1, "level": len(m.group(1)), "title": m.group(2).strip(), "anchor": anchor})
    for k, h in enumerate(heads):
        end = len(lines)
        for h2 in heads[k + 1:]:                       # the section's own text: up to the next heading of any level
            end = h2["line"] - 1
            break
        body = "\n".join(lines[h["line"]:end])
        h["end"] = end
        h["words"] = len(re.findall(r"[A-Za-z0-9]+", re.sub(r"<[^>]+>", " ", body)))
        h["pictures"] = len(re.findall(r"<img\b|!\[", body))
    return heads


def changelog_dates() -> dict:
    out = {}
    months = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
                                          "Dec"), 1)}
    for m in re.finditer(r"^## (\d+\.\d+\.\d+) – (\d+) (\w{3})\w* (\d{4})", open(os.path.join(ROOT, "CHANGELOG.md"),
                                                                               encoding="utf-8").read(), re.M):
        out[m.group(1)] = datetime.date(int(m.group(4)), months[m.group(3)], int(m.group(2)))
    return out


def blame_dates() -> list:
    """The commit date of every line of the guide (git blame), index 0 = line 1."""
    raw = subprocess.run(["git", "blame", "--line-porcelain", "docs/USER-GUIDE.md"], cwd=ROOT, capture_output=True,
                         text=True, check=True).stdout
    dates = []
    for ln in raw.split("\n"):
        if ln.startswith("committer-time "):
            dates.append(datetime.date.fromtimestamp(int(ln.split()[1])))
    return dates


def churn() -> dict:
    raw = subprocess.run(["git", "log", "--since=2026-11-20", "--format=%ad|%s", "--date=short", "--",
                          "docs/USER-GUIDE.md"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    days = collections.Counter()
    tasks = collections.defaultdict(set)
    for ln in raw.strip().split("\n"):
        if not ln:
            continue
        d, s = ln.split("|", 1)
        days[d] += 1
        t = re.search(r"\b(?:[Tt]ask )?(0\d{3}[a-z]?)\b", s)
        if t:
            tasks[d].add(t.group(1))
    n = len(days)
    return {"commits_since_20_nov": sum(days.values()), "days": n,
            "commits_per_day": round(sum(days.values()) / max(n, 1), 1),
            "tasks_per_day": round(sum(len(v) for v in tasks.values()) / max(n, 1), 1),
            "busiest_day": max(days.items(), key=lambda kv: kv[1]) if days else None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    args = ap.parse_args(argv)
    text = open(GUIDE, encoding="utf-8").read()
    visible = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    heads = sections(text)
    anchors = [h["anchor"] for h in heads if h["anchor"]]
    all_ids = re.findall(r'<a id="([^"]+)"></a>', visible)
    links = re.findall(r"\]\(#([^)]+)\)|href=\"#([^\"]+)\"", visible)
    links = [a or b for a, b in links]
    broken_links = sorted({x for x in links if x not in all_ids})
    pics = re.findall(r'src="(img/[^"]+)"|\]\((img/[^)]+)\)', visible)
    pics = [a or b for a, b in pics]
    img_dir = os.path.join(ROOT, "docs", "img")
    on_disk = set(os.listdir(img_dir))
    missing = sorted({p for p in pics if os.path.basename(p) not in on_disk})
    unused = sorted(on_disk - {os.path.basename(p) for p in pics})
    img_bytes = sum(os.path.getsize(os.path.join(img_dir, f)) for f in on_disk)

    from fresing_render.core import functions as F
    funcs = list(F.FUNCTIONS.values())
    no_guide = [f.id for f in funcs if not f.guide]
    bad_guide = [f.id for f in funcs if f.guide and f.guide not in all_ids]
    by_anchor = collections.defaultdict(list)
    for f in funcs:
        if f.guide:
            by_anchor[f.guide].append(f.id)
    named = set(by_anchor)
    orphan_sections = [h["anchor"] for h in heads if h["anchor"] and h["anchor"] not in named and h["level"] >= 3]

    # staleness: a function changed (or came) later than its section was last edited
    dates = changelog_dates()
    blame = blame_dates()
    head_by_anchor = {h["anchor"]: h for h in heads if h["anchor"]}
    stale = []
    for f in funcs:
        h = head_by_anchor.get(f.guide)
        v = f.changed or f.since
        if not h or v not in dates:
            continue
        # the section's own lines plus its sub-sections (up to the next heading of the same or a higher level)
        k = heads.index(h)
        end = len(blame)
        for h2 in heads[k + 1:]:
            if h2["level"] <= h["level"]:
                end = h2["line"] - 1
                break
        last = max(blame[h["line"] - 1:end])
        if (dates[v] - last).days > 2:          # a task edits the guide before its merge: 2 days of slack
            stale.append((f.id, v, str(dates[v]), str(last)))

    no_pic = [h for h in heads if h["level"] in (2, 3) and h["pictures"] == 0]
    no_pic_tree = []
    for k, h in enumerate(heads):                 # no picture in the section nor in any of its sub-sections
        if h["level"] not in (2, 3):
            continue
        end = len(text.split("\n"))
        for h2 in heads[k + 1:]:
            if h2["level"] <= h["level"]:
                end = h2["line"] - 1
                break
        if sum(x["pictures"] for x in heads if h["line"] <= x["line"] <= end) == 0:
            no_pic_tree.append(h["anchor"] or h["title"])
    chapters = [h for h in heads if h["level"] == 2]
    chap_words = []
    for k, h in enumerate(chapters):
        end = chapters[k + 1]["line"] if k + 1 < len(chapters) else 10 ** 9
        chap_words.append((h["title"][:40], sum(x["words"] for x in heads if h["line"] <= x["line"] < end)))
    longest = sorted(heads, key=lambda h: -h["words"])[:5]

    out = {
        "markdown_bytes": len(text.encode()), "markdown_lines": text.count("\n") + 1,
        "headings": collections.Counter(h["level"] for h in heads),
        "headings_without_anchor": [h["title"] for h in heads if not h["anchor"] and h["level"] >= 2],
        "anchors": len(all_ids), "duplicate_anchors": sorted({a for a in all_ids if all_ids.count(a) > 1}),
        "words": sum(h["words"] for h in heads),
        "pictures_referenced": len(pics), "pictures_on_disk": len(on_disk), "pictures_mb": round(img_bytes / 1e6, 1),
        "pictures_missing": missing, "pictures_unused": unused,
        "internal_links": len(links), "broken_internal_links": broken_links,
        "functions": len(funcs), "functions_without_guide": len(no_guide),
        "functions_with_bad_anchor": bad_guide,
        "sections_named_by_functions": len(named), "functions_sharing_a_section_max": max(map(len, by_anchor.values())),
        "level3plus_sections_no_function_names": len(orphan_sections),
        "sections_l2_l3": len([h for h in heads if h["level"] in (2, 3)]),
        "sections_l2_l3_no_picture_own_text": len(no_pic),
        "sections_l2_l3_no_picture_incl_subsections": len(no_pic_tree),
        "functions_section_older_than_change": len(stale), "stale_examples": stale[:12],
        "chapter_words": chap_words, "longest_sections": [(h["anchor"], h["words"]) for h in longest],
        "churn": churn(),
    }
    out["headings"] = dict(out["headings"])
    for k, v in out.items():
        print(f"{k}: {v}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
