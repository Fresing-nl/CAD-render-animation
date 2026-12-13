"""DRAFT (task 0659, findings only – not in tools/): compare tonight's PC check on the test box with earlier nights.

The box keeps one small JSON file per night and mode in its own archive folder (outside the runner's work folder):

    <archive>/<YYYY-MM-DD>_<mode>.json      = core.run_record(run) of that night's run (what history.json keeps of a
                                               run: app version, mode, key, date, finished, lines {id: {status,
                                               seconds, metrics {name: value}}})

``history.json`` keeps only 5 runs per kind (``core.KEEP_RUNS_PER_KEY``), so the box copies the newest record out of
it into the archive after every run (``--take <history.json> --archive <dir>``) and compares from the archive.

What counts (the same rules as the PC check's own report, ``pccheck/core.py``, so the box and the owner's PC agree):
  * reference = the median of the last ``--nights`` (default 5) earlier nights of the same kind where the line was OK;
  * slower    = more than ``--factor`` (default 1.25; Stress 1.15) x the reference AND at least 1 s more (metrics in
                s: 0.2 s; in ms: 2 ms – the core's thresholds);
  * a rate (a metric whose name or unit says "/s", "per second", "a second") is slower when it DROPS below
    reference / factor;
  * failed now but OK last night = "newly failing"; OK now but failed last night = "fixed";
  * a line slower on ``--confirm`` (default 2) nights in a row is a "slowdown worth a task" (one slow night is noise:
    a Windows update, a virus scan, the box warm) – the lead writes a task only for those.
  * new lines (no earlier night) are listed, never judged.

Output: a Markdown table on stdout (for $GITHUB_STEP_SUMMARY and the job log – a chat cannot download artifacts, it
reads logs), "::warning::" lines when --github, a JSON summary with --json, and the exit code:
  0 = nothing to look at, 1 = newly failing lines or a confirmed slowdown, 2 = bad input.
A box run never fails its job on exit 1 (the workflow uses `continue-on-error` / prints only): the night is a report.

Pure Python 3.10+, no Blender, no network. Try it: python3 tasks/0659/box_compare.py --selftest
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys

OK, FAILED, SKIPPED = "OK", "FAILED", "skipped"           # as pccheck/core.py
SLOWER = 1.25
SLOWER_BY_MODE = {"stress": 1.15}
MIN_S, MIN_METRIC_S, MIN_METRIC_MS = 1.0, 0.2, 2.0
NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9+_-]+)\.json$")
RATE = re.compile(r"(/s\b|per second|a second|frames/s|pictures/s|fps)", re.I)


# ---------------------------------------------------------------------------
# the archive
# ---------------------------------------------------------------------------

def load(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or not isinstance(data.get("lines"), dict):
        raise ValueError(f"{path}: not a PC-check run record")
    return data


def nights(archive: str, key: str) -> list[tuple[str, dict]]:
    """(date, record) of one kind, oldest first."""
    out = []
    for fn in sorted(os.listdir(archive)):
        m = NAME.match(fn)
        if not m:
            continue
        rec = load(os.path.join(archive, fn))
        if rec.get("key", m.group(2)) == key:
            out.append((m.group(1), rec))
    return out


def take(history_path: str, archive: str, date: str) -> list[str]:
    """Copy the newest record of every kind in history.json into the archive as <date>_<key>.json."""
    with open(history_path, encoding="utf-8") as fh:
        hist = json.load(fh)
    newest = {}
    for rec in hist.get("runs", []):
        newest[rec.get("key", rec.get("mode", "?"))] = rec        # later runs win
    os.makedirs(archive, exist_ok=True)
    written = []
    for key, rec in newest.items():
        if not str(rec.get("date", "")).startswith(date) and rec.get("date"):
            continue                                              # only tonight's runs
        safe = re.sub(r"[^a-z0-9+_-]", "-", key.lower())
        path = os.path.join(archive, f"{date}_{safe}.json")
        tmp = path + ".part"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1)
        os.replace(tmp, path)
        written.append(path)
    return written


# ---------------------------------------------------------------------------
# the comparison
# ---------------------------------------------------------------------------

def _mode(key: str) -> str:
    return key.split("+", 1)[0]


def is_rate(name: str) -> bool:
    return bool(RATE.search(name))


def reference(earlier: list[dict], line: str, metric: str | None = None) -> float | None:
    vals = []
    for rec in earlier:
        ln = rec["lines"].get(line, {})
        if ln.get("status") != OK:
            continue
        v = ln.get("seconds") if metric is None else ln.get("metrics", {}).get(metric)
        if isinstance(v, (int, float)):
            vals.append(float(v))
    return statistics.median(vals) if vals else None


def slow_line(now: dict, earlier: list[dict], line: str, factor: float) -> list[str]:
    """Why this line is slower tonight ([] = it is not)."""
    ln = now["lines"][line]
    why = []
    ref = reference(earlier, line)
    s = ln.get("seconds")
    if ref is not None and isinstance(s, (int, float)) and s > ref * factor and s - ref >= MIN_S:
        why.append(f"{s:.1f} s vs {ref:.1f} s")
    for name, v in (ln.get("metrics") or {}).items():
        if not isinstance(v, (int, float)):
            continue
        mref = reference(earlier, line, name)
        if mref is None or mref == 0:
            continue
        if is_rate(name):
            if v < mref / factor:
                why.append(f"{name}: {v:g} vs {mref:g} (a rate: lower is slower)")
        elif "ms" in name.lower() or name.lower().endswith("(ms)"):
            if v > mref * factor and v - mref >= MIN_METRIC_MS:
                why.append(f"{name}: {v:g} vs {mref:g}")
        elif v > mref * factor and v - mref >= MIN_METRIC_S and not _not_a_time(name):
            why.append(f"{name}: {v:g} vs {mref:g}")
    return why


def _not_a_time(name: str) -> bool:
    """Metric values carry no unit in the history (core.run_record drops it): counts, sizes and memory are not times.
    Memory is judged on its own (MB / GB in the name) – listed, not flagged, until build task B4 keeps the units."""
    n = name.lower()
    return any(w in n for w in ("count", "parts", "triangles", "objects", "mb", "gb", "kb", "memory", "%", "deg",
                                "mm", "µm", "lines", "rows", "frames", "files"))


def compare(archive: str, key: str, nights_back: int = 5, confirm: int = 2, factor: float | None = None) -> dict:
    series = nights(archive, key)
    if not series:
        return {"key": key, "error": "no nights in the archive"}
    factor = factor or SLOWER_BY_MODE.get(_mode(key), SLOWER)
    date, now = series[-1]
    before = [r for _, r in series[:-1]]
    earlier = list(reversed(before))[:nights_back]               # newest first, as core.earlier_runs
    last = before[-1] if before else None
    out = {"key": key, "date": date, "app": now.get("app"), "compared_with": len(earlier), "factor": factor,
           "finished": now.get("finished", False), "newly_failing": [], "still_failing": [], "fixed": [],
           "slower": [], "confirmed": [], "new_lines": [], "gone_lines": []}
    for line, ln in sorted(now["lines"].items()):
        was = last["lines"].get(line) if last else None
        st = ln.get("status")
        if was is None:
            out["new_lines"].append(line)
        if st == FAILED:
            (out["still_failing"] if was and was.get("status") == FAILED else out["newly_failing"]).append(line)
            continue
        if was and was.get("status") == FAILED and st == OK:
            out["fixed"].append(line)
        if st != OK:
            continue
        why = slow_line(now, earlier, line, factor)
        if not why:
            continue
        out["slower"].append({"line": line, "why": "; ".join(why)})
        # confirmed: slower on `confirm` nights in a row, each against its own earlier nights
        streak = 1
        for back in range(1, confirm):
            if len(series) - 1 - back < 1:
                break
            d_prev, r_prev = series[-1 - back]
            prior = list(reversed([r for _, r in series[:-1 - back]]))[:nights_back]
            if line in r_prev["lines"] and r_prev["lines"][line].get("status") == OK and \
                    slow_line(r_prev, prior, line, factor):
                streak += 1
            else:
                break
        if streak >= confirm:
            out["confirmed"].append(line)
    if last:
        out["gone_lines"] = sorted(set(last["lines"]) - set(now["lines"]))
    return out


def markdown(res: dict) -> str:
    if res.get("error"):
        return f"### Box – {res['key']}: {res['error']}\n"
    head = (f"### Box – {res['key']} on {res['date']} (app {res['app']}), against {res['compared_with']} earlier "
            f"night(s), slower = more than {res['factor']:.2f} x\n")
    if not res["finished"]:
        head += "\n**The run did not finish** (cancelled, crashed or out of time): the lines below are what it reached.\n"
    rows = ["| What | Lines |", "| --- | --- |"]
    for label, k in (("❌ newly failing", "newly_failing"), ("❌ still failing", "still_failing"),
                     ("🐢 slower 2+ nights – worth a task", "confirmed"), ("✅ fixed", "fixed"),
                     ("➕ new lines", "new_lines"), ("➖ gone since last night", "gone_lines")):
        if res[k]:
            rows.append(f"| {label} | {', '.join(res[k])} |")
    slow = [f"| 🐢 {s['line']} | {s['why']} |" for s in res["slower"]]
    if slow:
        rows += ["", "| Slower tonight | How much |", "| --- | --- |"] + slow
    if len(rows) == 2 and not slow:
        rows = ["Nothing to look at: no new failure, nothing slower."]
    return head + "\n" + "\n".join(rows) + "\n"


def verdict(res: dict) -> int:
    return 1 if res.get("newly_failing") or res.get("confirmed") else 0


# ---------------------------------------------------------------------------
# a self-test with made-up nights (no box needed)
# ---------------------------------------------------------------------------

def _selftest() -> int:
    import tempfile
    d = tempfile.mkdtemp()

    def night(day, seconds, status=OK, rate=30.0, extra=None):
        lines = {"render.gpu": {"status": OK, "seconds": seconds, "metrics": {"seconds per frame": seconds / 4}},
                 "stress.orbit": {"status": OK, "seconds": 40, "metrics": {"turning pictures/s": rate}},
                 "queue.eevee": {"status": status, "seconds": 60, "metrics": {}}}
        lines.update(extra or {})
        rec = {"app": "0.2.500", "mode": "full", "key": "full", "date": day, "finished": True, "lines": lines}
        with open(os.path.join(d, f"{day}_full.json"), "w", encoding="utf-8") as fh:
            json.dump(rec, fh)

    for i, s in enumerate((10.0, 10.4, 9.8, 10.1, 10.0)):
        night(f"2027-01-0{i + 1}", s)
    night("2027-01-06", 14.0, rate=20.0)                                   # slower once, rate dropped
    r = compare(d, "full")
    assert [s["line"] for s in r["slower"]] == ["render.gpu", "stress.orbit"], r
    assert r["confirmed"] == [] and verdict(r) == 0, r
    night("2027-01-07", 14.5, status=FAILED, rate=19.0, extra={"new.line": {"status": OK, "seconds": 1}})
    r = compare(d, "full")
    assert r["newly_failing"] == ["queue.eevee"] and set(r["confirmed"]) == {"render.gpu", "stress.orbit"}, r
    assert r["new_lines"] == ["new.line"] and verdict(r) == 1, r
    night("2027-01-08", 10.0)
    r = compare(d, "full")
    assert r["fixed"] == ["queue.eevee"] and r["gone_lines"] == ["new.line"] and not r["slower"], r
    print(markdown(r))
    print("selftest OK")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--archive", help="folder with <date>_<kind>.json nights")
    ap.add_argument("--take", metavar="HISTORY_JSON", help="first copy tonight's runs from history.json into --archive")
    ap.add_argument("--date", help="tonight's date YYYY-MM-DD (with --take)")
    ap.add_argument("--key", action="append", help="kind(s) to compare: full, stress, heavy, quick … (default: all "
                                                   "kinds with a night on the newest date)")
    ap.add_argument("--nights", type=int, default=5)
    ap.add_argument("--confirm", type=int, default=2)
    ap.add_argument("--json", help="write the results here")
    ap.add_argument("--github", action="store_true", help="also print ::warning:: lines")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.archive:
        ap.error("--archive is needed")
    try:
        if a.take:
            if not a.date:
                ap.error("--take needs --date")
            take(a.take, a.archive, a.date)
        files = sorted(f for f in os.listdir(a.archive) if NAME.match(f))
        if not files:
            print("No nights in the archive yet.")
            return 0
        newest = NAME.match(files[-1]).group(1)
        keys = a.key or sorted({load(os.path.join(a.archive, f)).get("key", NAME.match(f).group(2))
                                for f in files if f.startswith(newest)})
        results = [compare(a.archive, k, a.nights, a.confirm) for k in keys]
    except (OSError, ValueError) as exc:
        print(f"box_compare: {exc}", file=sys.stderr)
        return 2
    for r in results:
        print(markdown(r))
        if a.github:
            for line in r.get("newly_failing", []):
                print(f"::warning title=Box {r['key']}::{line} failed tonight (OK the night before)")
            for line in r.get("confirmed", []):
                print(f"::warning title=Box {r['key']}::{line} slower two nights in a row – worth a task")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=1)
    return max((verdict(r) for r in results), default=0)


if __name__ == "__main__":
    sys.exit(main())
