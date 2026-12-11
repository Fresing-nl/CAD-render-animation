"""Judge a PC check run for the automatic tests on GitHub (task 0032).

    python tools/ci_check_pccheck.py <last_run.txt> [--title "Windows PC check"] [--min-lines 27] [--mode full]

Reads the text block the PC check writes next to its history (<settings>/config/fresing_pccheck/
last_run.txt, the same text the owner copies into the lead chat). Passes (exit code 0) when:
  - the run finished (no "DID NOT FINISH"),
  - no line FAILED,
  - every skipped line says "no graphics card" (GitHub's runners have none) - a line skipped because
    the line it needs failed, or for any other reason, is a problem,
  - there are at least --min-lines lines, and (``--mode full | heavy | tour``, also the default when no --min-lines is
    given) every line id the code declares for that mode is in the block (a line that silently disappears fails).
Task 0585a: there is no count to raise here any more – the ids are read from the code at the same commit
(``ci_pccheck_lines.declared``), and the precheck refuses a line that vanished without an entry in
``tools/pccheck_removed.txt``.
The verdict goes to the console, the GitHub job summary and error annotations.
"""

from __future__ import annotations

import argparse
import os
import re
import sys

ROW = re.compile(r"^(?:NEW )?\[(?P<tag> OK |FAIL|SKIP)\] (?P<id>[\w.]+) (?P<secs>[\d.]+) s(?P<rest>.*)$")
ALLOWED_SKIP = "no graphics card"


def declared(mode: str = "full") -> list[str]:
    """Task 0585a: the line ids the code declares for a run of ``mode`` ("full", "heavy", "tour")."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ci_pccheck_lines
    return ci_pccheck_lines.declared()[mode]


def judge(text: str, min_lines: int = 0, want=None) -> tuple[list[tuple[str, str, str, str]], list[str]]:
    """Return (rows, problems). Rows: (state, line id, seconds, detail). ``want``: line ids that must each be in the
    block (task 0585a)."""
    rows, problems = [], []
    lines = text.splitlines()
    if not lines or not lines[0].startswith("Fresing Render PC check"):
        return rows, ["no PC check text block (the check did not run or did not finish)"]
    if "DID NOT FINISH" in lines[0]:
        problems.append("the PC check did not finish")
    for ln in lines:
        m = ROW.match(ln)
        if not m:
            continue
        tag, lid, secs, rest = m.group("tag"), m.group("id"), m.group("secs"), m.group("rest")
        detail = rest.split("|", 1)[1].strip() if "|" in rest else ""
        if tag == "FAIL":
            rows.append(("FAILED", lid, secs, detail))
            problems.append(f"{lid}: {detail}")
        elif tag == "SKIP":
            ok = ALLOWED_SKIP in detail
            rows.append(("skipped" if ok else "SKIP not allowed", lid, secs, detail))
            if not ok:
                problems.append(f"{lid} skipped: {detail}")
        else:
            rows.append(("OK", lid, secs, detail))
    if len(rows) < min_lines:
        problems.append(f"only {len(rows)} lines, at least {min_lines} expected")
    if want is not None and lines and lines[0].startswith("Fresing Render PC check"):
        seen = {r[1] for r in rows}
        missing = [i for i in want if i not in seen]
        if missing:
            problems.append(f"{len(missing)} line(s) the code declares are not in the report: "
                            f"{', '.join(missing[:12])}{' …' if len(missing) > 12 else ''}")
    return rows, problems


def print_line_secs(rows, platform: str) -> None:
    """Task 0583a: one log line with the seconds of every line that ran (OK), read by ``ci_status.py --record`` into
    tools/ci_layout_times.json (pcc_linux / pcc_windows) – the planner packs the pieces by them."""
    import json
    secs = {lid: float(s) for state, lid, s, _d in rows if state == "OK"}
    if secs:
        print(f"PCC_LINE_SECS {platform} " + json.dumps(secs, sort_keys=True), flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("block")
    ap.add_argument("--title", default="PC check")
    ap.add_argument("--min-lines", type=int, default=None)
    ap.add_argument("--mode", choices=("full", "heavy", "tour"), default=None,
                    help="want every line id the code declares for this mode (the default: full, without --min-lines)")
    args = ap.parse_args(argv)
    try:
        with open(args.block, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        text = ""
        print(f"cannot read {args.block}: {exc}")
    mode = args.mode or (None if args.min_lines is not None else "full")
    rows, problems = judge(text, args.min_lines or 0, declared(mode) if mode else None)
    out = [f"### {args.title}: {'FAILED' if problems else 'passed'}", "", "| Line | Result | Time | Detail |",
           "| --- | --- | --- | --- |"]
    for state, lid, secs, detail in rows:
        mark = "✅" if state == "OK" else ("⏭️" if state == "skipped" else "❌")
        out.append(f"| {lid} | {mark} {state} | {secs} s | {detail.replace('|', '/')[:150]} |")
    if problems:
        out += ["", "**Problems:**", ""] + [f"- {p}" for p in problems]
    summary = "\n".join(out) + "\n"
    print(text)
    print(summary)
    print_line_secs(rows, "windows" if os.name == "nt" else "linux")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(summary + "\n")
    for p in problems:
        print(f"::error title={args.title}::{p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
