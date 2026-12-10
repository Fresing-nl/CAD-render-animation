"""Task 0589: sums up a prototype run's log.json (rate, delay, CPU, how well the tool follows the tags)."""
import json
import sys


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p / 100 * len(xs)))] if xs else None


def summary(path, server_cpu_s=None):
    log = json.load(open(path))
    rows = log["rows"]
    live = [r for r in rows if r["state"] == "live" and r["age_ms"] is not None]
    wall = log["wall_s"]
    err = []
    for r in live:
        t = r["tags"]
        if '"DB_Axes"."X_Act"' in t:
            err.append(max(abs(r["tool_dx_mm"] - t['"DB_Axes"."X_Act"']), abs(r["tool_dy_mm"] - t['"DB_Axes"."Y_Act"']),
                           abs(r["tool_dz_mm"] - t['"DB_Axes"."Z_Act"'])))
    out = {
        "updates": len(rows), "updates_per_s": round(len(rows) / wall, 1),
        "set_and_update_ms_median": pct([r["set_ms"] for r in rows], 50),
        "set_and_update_ms_p95": pct([r["set_ms"] for r in rows], 95),
        "age_ms_median": pct([r["age_ms"] for r in live], 50), "age_ms_p95": pct([r["age_ms"] for r in live], 95),
        "age_ms_max": max((r["age_ms"] for r in live), default=None),
        "tool_vs_tags_mm_max": round(max(err), 4) if err else None,
        "client_cpu_pct_of_one_core": round(100 * log["cpu_s"] / wall, 1),
        "notifications_per_s": round(log["notifications"] / wall, 1),
        "setup_s": log["setup_s"], "events": log["events"],
    }
    if server_cpu_s is not None:
        out["server_cpu_pct_of_one_core"] = round(100 * server_cpu_s / wall, 1)
    return out


if __name__ == "__main__":
    print(json.dumps(summary(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None), indent=1))
