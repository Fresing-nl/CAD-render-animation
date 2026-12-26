"""Task 0770: what a test machine needs – read the result files of ``tools/local_run.py`` and work out a full run's time
on other sizes of machine.

    python3 tools/local_sizing.py ~/fr-local/*/result.json               # the table: threads x memory
    python3 tools/local_sizing.py a/result.json --threads 12 --cores 6 --memory 32   # one machine
    python3 tools/local_sizing.py cpu/result.json --gpu-run gpu/result.json        # what the graphics card adds
    python3 tools/local_sizing.py … --markdown                                       # the tables for SIZING.md

**From measured pieces to a full run.** A result file holds the pieces that ran (``--sample``, ``--only`` or all) and
the whole plan with GitHub's planned minutes. A piece that did not run gets the numbers of the measured pieces of its
own kind (pytest / plain pytest / pytest with the self-test / demo / real app / PC check / Heavy / tour pieces):
its processor time = its planned minutes x the kind's measured processor seconds per planned minute (the median),
its cores busy and memory = the kind's median / largest. The share of the plan that was really measured is printed –
a full run (every piece) needs no fill.

**The machine model** (said plainly, so the numbers can be checked against a measured run):

* capacity in cores: ``cores + SMT_GAIN x (threads - cores)`` – a second thread on a core adds ~``SMT_GAIN`` of a core;
* speed per core: the yardstick of ``tests/steady.py`` (``machine.yardstick``: 1.0 = the 4-core web machine); a target
  machine without its own result file keeps the measured machine's speed unless ``--speed`` says otherwise;
* each piece needs its processor time and can keep at most its measured *cores busy* at work at once; running pieces
  share the capacity (each slowed alike when they ask more than there is);
* a piece starts (longest first, as GitHub's matrices) when its cores fit beside the running ones and its peak memory
  fits in the machine's memory less ``OS_GB`` for the system (and WSL2's own share); a piece larger than that never
  starts – the machine is too small;
* disk: the run's folders at their fullest (each running piece's kept files + a worktree of ``CHECKOUT_GB`` per
  piece at once) and what a full run writes in all (wear of the SSD).

``calibration`` = the measured session's wall time / the model's time for the same pieces on the same machine (with
its ``--max-parallel``): applied to every prediction from that file, printed beside it.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import sys

SMT_GAIN = 0.3              # a second thread on a core: +30 % of a core (expectation, see the docstring)
OS_GB = 3.0                 # memory for Windows / Ubuntu itself beside the tests (expectation)
CHECKOUT_GB = 0.7           # a slot's worktree of the repository (650 MB measured on the web machine, 21 Dec 2026)
INSTALL_GB = 6.0            # Blender 5.2.3 + the venv + the wheels, once (measured: ~5.5 GB on the web machine)
STEP_S = 5.0                # the model's time step
THREADS = (6, 8, 12, 16, 24)
MEMORY = (32, 64, 96)
CARD_WORDS = re.compile(r"no GL context|EEVEE cannot|EEVEE could not|graphics card|NO_GPU", re.I)
KINDS = ("pytest", "pytest-plain", "pytest-selftest", "demo", "real", "r-pccheck", "r-heavy", "r-tour")


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    if d.get("format") != 1:
        raise SystemExit(f"{path}: not a result file of tools/local_run.py (format {d.get('format')})")
    d["_path"] = path
    return d


def sub_kind(x: dict) -> str:
    """local_run.what_kind without importing the planner (a result file is enough)."""
    s = x["spec"]
    if x["kind"] == "pytest":
        return "pytest-selftest" if s["selftest"] else ("pytest" if s["xdist"] else "pytest-plain")
    if x["kind"] == "real" and s.get("pcc"):
        kinds = sorted({c["pcc"] for c in json.loads(s["pcc"])})
        return {"full": "r-pccheck", "heavy": "r-heavy", "tour": "r-tour"}[kinds[0]]
    return x["kind"]


def _fallback(kind: str) -> list[str]:
    """Where a kind with no measured piece takes its numbers from (nearest kind first)."""
    order = {"pytest": ["pytest-plain", "pytest-selftest"], "pytest-plain": ["pytest", "pytest-selftest"],
             "pytest-selftest": ["pytest", "pytest-plain"], "demo": ["pytest-plain", "pytest"],
             "real": ["r-tour", "r-pccheck", "r-heavy"], "r-pccheck": ["r-tour", "real", "r-heavy"],
             "r-heavy": ["r-pccheck", "r-tour", "real"], "r-tour": ["r-pccheck", "real", "r-heavy"]}
    return [kind] + order.get(kind, []) + [k for k in KINDS if k not in order.get(kind, []) and k != kind]


STOPPED_EARLY = 0.6         # a failed piece under this share of its kind's usual time did not do its whole work


def _whole(r: dict, x: dict, done: dict, plan: dict) -> bool:
    """A failed piece counts as measured when it ran about as long as the passed ones of its kind (against the plan):
    one that stopped at its first check would make the machine look quicker than it is."""
    if r["status"] == "passed":
        return True
    usual = [v["wall_s"] / max(0.1, plan[i]["planned"]) for i, v in done.items()
             if v["status"] == "passed" and i in plan and sub_kind(plan[i]) == sub_kind(x)]
    return not usual or r["wall_s"] / max(0.1, x["planned"]) >= STOPPED_EARLY * statistics.median(usual)


def pieces(d: dict) -> tuple[list[dict], dict]:
    """Every Linux piece of the plan with ``cpu_s`` (at the measured machine's speed), ``busy`` (cores it keeps busy at
    most), ``mem_gb``, ``kept_gb``, ``written_gb`` and ``measured`` (True / False); and the per-kind numbers used."""
    done = {k: v for k, v in d["pieces"].items() if v.get("status") in ("passed", "failed") and v.get("wall_s") is not None}
    by_kind: dict[str, list[dict]] = {}
    plan = {x["id"]: x for x in d["plan"]["pieces"]}
    whole = {pid for pid, r in done.items() if pid in plan and _whole(r, plan[pid], done, plan)}
    done = {pid: r for pid, r in done.items() if pid in whole}
    for pid, r in done.items():
        x = plan.get(pid)
        if x:
            by_kind.setdefault(sub_kind(x), []).append(dict(r, planned_min=x["planned"]))
    rates = {}
    for k, rs in by_kind.items():
        rates[k] = {"n": len(rs),
                    "cpu_per_planned_min": statistics.median(r["cpu_s"] / max(0.1, r["planned_min"]) for r in rs),
                    "wall_per_planned_min": statistics.median(r["wall_s"] / 60 / max(0.1, r["planned_min"]) for r in rs),
                    "busy": statistics.median(max(0.2, r["cpu_s"] / max(1.0, r["wall_s"])) for r in rs),
                    "mem_gb": max(r["peak_pss_mb"] for r in rs) / 1024,
                    "kept_gb": statistics.median(r.get("kept_mb", 0) for r in rs) / 1024,
                    "written_per_planned_min": statistics.median(r.get("written_mb", 0) / max(0.1, r["planned_min"])
                                                                  for r in rs) / 1024}
    out = []
    for x in d["plan"]["pieces"]:
        k = sub_kind(x)
        r = done.get(x["id"])
        if r:
            out.append({"id": x["id"], "kind": k, "planned": x["planned"], "measured": True, "cpu_s": r["cpu_s"],
                        "wall_s": r["wall_s"], "busy": max(0.2, r["cpu_s"] / max(1.0, r["wall_s"])),
                        "mem_gb": r["peak_pss_mb"] / 1024, "kept_gb": r.get("kept_mb", 0) / 1024,
                        "written_gb": r.get("written_mb", 0) / 1024})
            continue
        src = next((rates[f] for f in _fallback(k) if f in rates), None)
        if src is None:
            raise SystemExit(f"{d['_path']}: no measured piece at all")
        cpu = src["cpu_per_planned_min"] * x["planned"]
        out.append({"id": x["id"], "kind": k, "planned": x["planned"], "measured": False, "cpu_s": cpu,
                    "wall_s": src["wall_per_planned_min"] * x["planned"] * 60, "busy": src["busy"],
                    "mem_gb": src["mem_gb"], "kept_gb": src["kept_gb"],
                    "written_gb": src["written_per_planned_min"] * x["planned"]})
    return out, rates


def capacity(cores: float, threads: float, smt: float = SMT_GAIN) -> float:
    return cores + smt * max(0.0, threads - cores)


def simulate(ps: list[dict], cap: float, memory_gb: float, speed: float = 1.0, slots: int | None = None,
             os_gb: float = OS_GB) -> dict:
    """The model's full run: {"minutes", "peak_mem_gb", "peak_disk_gb", "most_at_once", "median_at_once",
    "too_big": [ids], "mem_waits_min"} – ``cap`` cores, ``speed`` per core relative to the measured machine."""
    room = memory_gb - os_gb
    too_big = [p["id"] for p in ps if p["mem_gb"] > room]
    todo = sorted((p for p in ps if p["id"] not in too_big), key=lambda p: (-p["cpu_s"] / p["busy"], p["id"]))
    run: list[dict] = []
    t = 0.0
    peak_mem = peak_disk = 0.0
    counts = []
    mem_wait = 0.0
    while todo or run:
        demand = sum(p["busy"] for p in run)
        mem = sum(p["mem_gb"] for p in run)
        while todo and (not run or (demand + todo[0]["busy"] <= cap + 1e-9 and mem + todo[0]["mem_gb"] <= room
                                    and (slots is None or len(run) < slots))):
            p = dict(todo.pop(0), left=None)
            p["left"] = p["cpu_s"]
            run.append(p)
            demand += p["busy"]
            mem += p["mem_gb"]
        if todo and run and demand + todo[0]["busy"] <= cap and mem + todo[0]["mem_gb"] > room:
            mem_wait += STEP_S / 60
        share = min(1.0, cap / demand) if demand else 1.0
        peak_mem = max(peak_mem, mem)
        peak_disk = max(peak_disk, sum(p["kept_gb"] for p in run) + CHECKOUT_GB * len(run))
        counts.append(len(run))
        dt = STEP_S
        for p in run:                                   # the step that ends the first piece exactly
            rate = p["busy"] * share * speed
            dt = min(dt, p["left"] / rate if rate > 0 else dt)
        dt = max(dt, 0.01)
        for p in run:
            p["left"] -= p["busy"] * share * speed * dt
        run = [p for p in run if p["left"] > 1e-6]
        t += dt
    return {"minutes": t / 60, "peak_mem_gb": peak_mem + os_gb, "peak_disk_gb": peak_disk + INSTALL_GB,
            "most_at_once": max(counts or [0]), "median_at_once": statistics.median(counts) if counts else 0,
            "too_big": too_big, "mem_waits_min": round(mem_wait, 1)}


def calibration(d: dict, ps: list[dict]) -> float:
    """The measured sessions' wall time / the model's time for those pieces on that machine (1.0 when unknown)."""
    measured = [p for p in ps if p["measured"]]
    sess = [s for s in d.get("sessions", []) if s.get("wall_s") and s.get("pieces")]
    if not measured or not sess:
        return 1.0
    m = d["machine"]
    cap = capacity(m["cpu"]["cores"], m["cpu"]["threads"])
    slots = d["options"].get("max_parallel")
    model = simulate(measured, cap, m["memory_gb"], slots=slots)["minutes"]
    real = sum(s["wall_s"] for s in sess) / 60
    return round(real / model, 3) if model > 0 else 1.0


def describe(d: dict) -> str:
    m = d["machine"]
    gpu = ", " + m["gpus"][0]["name"] if m.get("gpus") else ""
    return (f"{m['cpu']['model']} – {m['cpu']['cores']} cores / {m['cpu']['threads']} threads, {m['memory_gb']} GB"
            f"{gpu}{' (WSL2)' if m.get('wsl') else ''}, speed per thread {m.get('yardstick')}")


def report(d: dict, threads=THREADS, memory=MEMORY, smt: float = SMT_GAIN, speed: float | None = None,
           markdown: bool = False, out=sys.stdout) -> dict:
    ps, rates = pieces(d)
    k = calibration(d, ps)
    m = d["machine"]
    meas = [p for p in ps if p["measured"]]
    share = sum(p["planned"] for p in meas) / max(0.1, sum(p["planned"] for p in ps))
    total_cpu_h = sum(p["cpu_s"] for p in ps) / 3600
    written = sum(p["written_gb"] for p in ps)
    own = simulate(ps, capacity(m["cpu"]["cores"], m["cpu"]["threads"], smt), m["memory_gb"])
    sp = 1.0 if speed is None else speed
    p = print if out is sys.stdout else (lambda *a, **kw: print(*a, file=out, **kw))
    p(f"{d['_path']}\n  {describe(d)}")
    p(f"  measured: {len(meas)} of {len(ps)} pieces ({share:.0%} of the planned minutes); the rest filled from their "
      f"kind ({', '.join(f'{k2} {v['n']}' for k2, v in sorted(rates.items()))})")
    p(f"  a full run (Linux pieces): {total_cpu_h:.1f} processor-hours at this machine's speed, "
      f"{written:.0f} GB written; largest piece {max(x['mem_gb'] for x in ps):.1f} GB memory; "
      f"calibration {k} (measured / model)")
    p(f"  on this machine itself (model x calibration): {own['minutes'] * k:.0f} min, peak memory "
      f"{own['peak_mem_gb']:.0f} GB, disk {own['peak_disk_gb']:.0f} GB, up to {own['most_at_once']} pieces at once")
    rows = {}
    for mem in memory:
        rows[mem] = {}
        for th in threads:
            cores = th if th <= 6 else th / 2               # 6 threads: a 6-core without SMT; else 2 threads per core
            r = simulate(ps, capacity(cores, th, smt), mem, speed=sp)
            rows[mem][th] = r
    hdr = "threads (cores)"
    cols = [f"{th} ({th if th <= 6 else th // 2})" for th in threads]
    if markdown:
        p("\n| memory | " + " | ".join(f"{c} threads" for c in cols) + " |")
        p("| --- | " + " | ".join("---" for _ in cols) + " |")
        for mem in memory:
            cells = [(f"**too small** ({len(r['too_big'])} pieces)" if r["too_big"] else
                      f"{r['minutes'] * k:.0f} min") + (f" (waits for memory {r['mem_waits_min']:.0f} min)"
                                                          if r["mem_waits_min"] >= 1 else "")
                     for r in rows[mem].values()]
            p(f"| {mem} GB | " + " | ".join(cells) + " |")
    else:
        p(f"\n  full run, minutes (x{k} calibration, speed per core x{sp}):")
        p(f"  {'memory':>8} | " + " | ".join(f"{c:>13}" for c in [hdr] + cols[1:]) if False else
          f"  {'memory':>8} | " + " | ".join(f"{c:>9}" for c in cols))
        for mem in memory:
            cells = []
            for r in rows[mem].values():
                cells.append("too small" if r["too_big"] else f"{r['minutes'] * k:7.0f}{'*' if r['mem_waits_min'] >= 1 else ' '}")
            p(f"  {mem:>6}GB | " + " | ".join(f"{c:>9}" for c in cells))
        p("  * = pieces waited for memory; 'too small' = a piece needs more memory than there is")
        peak = max(r["peak_mem_gb"] for row in rows.values() for r in row.values())
        p(f"  memory at its fullest in these runs: up to {peak:.0f} GB; disk at its fullest "
          f"{max(r['peak_disk_gb'] for row in rows.values() for r in row.values()):.0f} GB")
    return {"calibration": k, "measured_share": share, "cpu_hours": total_cpu_h, "written_gb": written,
            "rows": {mem: {th: dict(r, minutes=r["minutes"] * k) for th, r in row.items()} for mem, row in rows.items()},
            "own": dict(own, minutes=own["minutes"] * k)}


def gpu_compare(cpu: dict, gpu: dict, out=sys.stdout) -> dict:
    """What the card added: the pieces that passed with and without --gpu (time, checks that ran instead of being
    skipped for want of a card). A piece that failed in either run says nothing: it may have stopped early."""
    a, b = cpu["pieces"], gpu["pieces"]
    same = [i for i in a if i in b and a[i].get("status") == b[i].get("status") == "passed"]
    fair = bool(cpu.get("options", {}).get("card_hidden")) or not cpu.get("machine", {}).get("gpus")
    rows = []
    for i in same:
        sa = {s.split(" – ")[0] for s in a[i].get("skips", []) if CARD_WORDS.search(s)} | set(a[i].get("gpu_skips", []))
        sb = {s.split(" – ")[0] for s in b[i].get("skips", [])} | set(b[i].get("gpu_skips", []))
        rows.append({"id": i, "kind": a[i]["kind"], "cpu_min": a[i]["wall_s"] / 60, "gpu_min": b[i]["wall_s"] / 60,
                     "more_checks": sorted(sa - sb), "gpu_mem_mb": b[i].get("gpu_mem_mb", 0),
                     "gpu_util_pct": b[i].get("gpu_util_pct", 0)})
    rows.sort(key=lambda r: r["gpu_min"] - r["cpu_min"])
    p = print if out is sys.stdout else (lambda *x: print(*x, file=out))
    tot_a = sum(r["cpu_min"] for r in rows)
    tot_b = sum(r["gpu_min"] for r in rows)
    p(f"\nWith the graphics card ({len(rows)} pieces passed in both runs): {tot_a:.0f} -> {tot_b:.0f} piece-minutes")
    if not fair:
        p("  NOT A COMPARISON: this PC's card was not hidden in the run without --gpu (local_run.py before 22 Dec 2026), "
          "so that run rendered on it too.")
    for r in rows[:12]:
        p(f"  {r['id']:>6} {r['kind']:<6} {r['cpu_min']:5.1f} -> {r['gpu_min']:5.1f} min, card up to "
          f"{r['gpu_mem_mb']} MB, {r['gpu_util_pct']:.0f} % busy" +
          (f"; checks no longer skipped: {len(r['more_checks'])}" if r["more_checks"] else ""))
    more = sorted({c for r in rows for c in r["more_checks"]})
    if more:
        p("  ran with the card instead of skipping:")
        for c in more[:40]:
            p(f"    {c}")
    return {"fair": fair, "pieces": len(rows), "cpu_min": tot_a, "gpu_min": tot_b, "more_checks": more}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("results", nargs="+", help="result.json files of tools/local_run.py")
    ap.add_argument("--threads", type=int, nargs="*", default=None, help=f"threads to work out (default {THREADS})")
    ap.add_argument("--cores", type=float, default=None, help="with one --threads: the cores of that machine")
    ap.add_argument("--memory", type=int, nargs="*", default=None, help=f"GB (default {MEMORY})")
    ap.add_argument("--speed", type=float, default=None, help="speed per core relative to the measured machine")
    ap.add_argument("--smt", type=float, default=SMT_GAIN, help="what a core's second thread adds (0 … 1)")
    ap.add_argument("--gpu-run", default=None, help="a --gpu result file of the same machine, to compare")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--json", action="store_true", help="print the numbers as JSON")
    a = ap.parse_args(argv)
    got = []
    for path in a.results:
        d = load(path)
        if a.cores and a.threads and len(a.threads) == 1:
            ps, _ = pieces(d)
            k = calibration(d, ps)
            mem = (a.memory or [d["machine"]["memory_gb"]])[0]
            r = simulate(ps, capacity(a.cores, a.threads[0], a.smt), mem, speed=a.speed or 1.0)
            print(f"{path}: {a.cores:g} cores / {a.threads[0]} threads, {mem} GB: "
                  + ("too small: " + ", ".join(r["too_big"]) if r["too_big"] else
                     f"{r['minutes'] * k:.0f} min, peak memory {r['peak_mem_gb']:.0f} GB, disk {r['peak_disk_gb']:.0f} GB"))
            continue
        got.append(report(d, tuple(a.threads or THREADS), tuple(a.memory or MEMORY), a.smt, a.speed, a.markdown))
    if a.gpu_run:
        got.append(gpu_compare(load(a.results[0]), load(a.gpu_run)))
    if a.json:
        print(json.dumps(got, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
