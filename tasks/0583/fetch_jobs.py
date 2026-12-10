"""Task 0583: fetch the jobs (with step times) of recent Tests runs into tasks/0583/data/jobs_<run>.json.

python3 tasks/0583/fetch_jobs.py <run id> ...   |   --recent N  (the last N successful Tests runs)
"""
import json, os, subprocess, sys

REPO = "Fresing-nl/CAD-render-animation"
OUT = os.path.join(os.path.dirname(__file__), "data")


def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", path]))


def jobs(run):
    out, page = [], 1
    while True:
        d = gh(f"repos/{REPO}/actions/runs/{run}/jobs?per_page=100&page={page}&filter=latest")
        out += d["jobs"]
        if len(d["jobs"]) < 100:
            return out
        page += 1


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    runs = []
    if argv[:1] == ["--recent"]:
        n = int(argv[1])
        d = gh(f"repos/{REPO}/actions/runs?per_page=100&status=success")
        runs = [r["id"] for r in d["workflow_runs"] if r["name"] == "Tests"][:n]
    else:
        runs = [int(a) for a in argv]
    for r in runs:
        p = os.path.join(OUT, f"jobs_{r}.json")
        if os.path.exists(p):
            continue
        run = gh(f"repos/{REPO}/actions/runs/{r}")
        js = jobs(r)
        slim = {"id": r, "branch": run["head_branch"], "title": run["display_title"], "created": run["created_at"],
                "updated": run["updated_at"], "attempt": run["run_attempt"], "conclusion": run["conclusion"],
                "jobs": [{"name": j["name"], "conclusion": j["conclusion"], "created": j["created_at"],
                          "started": j["started_at"], "completed": j["completed_at"], "runner": j.get("runner_name"),
                          "labels": j.get("labels"),
                          "steps": [{"name": s["name"], "started": s["started_at"], "completed": s["completed_at"],
                                     "conclusion": s["conclusion"]} for s in j.get("steps", [])]} for j in js]}
        json.dump(slim, open(p, "w"), indent=0)
        print(r, run["head_branch"], len(js), "jobs")


if __name__ == "__main__":
    main(sys.argv[1:])
