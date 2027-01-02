"""One read-only page for the lead. Times are UTC. Only --clock writes a file."""
from __future__ import annotations

import argparse
import base64
import os
import re
import subprocess
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import ci_precheck
import ci_status as ci
import merge_train as train
import task_list

ERRORS = (OSError, RuntimeError, subprocess.SubprocessError, ValueError, KeyError, TypeError,
          AttributeError, IndexError, train.Later)
UTC = timezone.utc


def instant(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.replace(tzinfo=dt.tzinfo or UTC).astimezone(UTC)


def git(folder, *args, data=None):
    return subprocess.run(["git", *args], cwd=folder, input=data, capture_output=True, check=True,
                          timeout=12, text=True, errors="replace", env=dict(os.environ, GIT_NO_LAZY_FETCH="1")).stdout


def heads(folder):
    result = {}
    for line in git(folder, "ls-remote", "--heads", "origin").splitlines():
        sha, branch = line.split("\trefs/heads/")
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError("incomplete ref")
        result[branch] = sha
    if not result:
        raise ValueError("no refs")
    return result


def local_dates(folder, refs):
    """Reuse commit objects already in this clone. No fetch, even in a partial clone."""
    data = "".join(s + "\n" for s in set(refs.values()))
    types = git(folder, "cat-file", "--batch-check", data=data)
    known = "".join(line.split()[0] + "\n" for line in types.splitlines() if " commit " in line)
    if not known:
        return {}
    dates = git(folder, "log", "--no-walk", "--format=%H %ct", "--stdin", data=known)
    return {sha: datetime.fromtimestamp(int(t), UTC) for sha, t in map(str.split, dates.splitlines())}


def activity(repo, since):
    """Latest push per ref. A complete window also rules out untouched branches in shallow clones."""
    pushes = {}
    try:
        for page in range(1, 21):
            events = ci_precheck.gh_api(f"repos/{repo}/activity?per_page=100&page={page}", 5)
            if not isinstance(events, list) or not events:
                break
            for event in events:
                when = instant(event["timestamp"])
                if when < since:
                    return pushes, True
                ref = event["ref"]
                if ref.startswith("refs/heads/"):
                    pushes.setdefault(ref[11:], (event["after"], when))
            if len(events) < 100:
                break
    except ERRORS:
        pass
    return pushes, False


def changed(folder, repo, refs, since, active, messages):
    pushes, complete = activity(repo, since)
    dates = local_dates(folder, refs) if not complete else {}
    selected = {}
    missing = defaultdict(list)
    for branch, sha in refs.items():
        if branch in pushes and pushes[branch][0] == sha:
            selected[branch] = (pushes[branch][1], "push")
        elif branch in pushes or branch in active or (not complete and sha not in dates):
            missing[sha].append(branch)
        elif sha in dates and dates[sha] >= since:
            selected[branch] = (dates[sha], "commit")

    def lookup(sha):
        if sha in dates:
            return dates[sha]
        try:
            row = ci_precheck.gh_api(f"repos/{repo}/commits/{sha}?per_page=1", 8)
            if row["sha"] == sha:
                messages[sha] = row["commit"].get("message", "")
                return instant(row["commit"]["committer"]["date"])
        except ERRORS:
            pass
        return None

    with ThreadPoolExecutor(12) as pool:
        for sha, when in zip(missing, pool.map(lookup, missing)):
            for branch in missing[sha]:
                if when is None or when >= since or branch in active or branch in pushes:
                    selected[branch] = (when, "commit")
    return selected


def startable(status, done):
    if "brief later" in status:
        return False
    if re.match(r"^(?:open\s*[-–]\s*)?can start\b", status):
        return True
    waits = re.fullmatch(r"open\s*[-–]\s*after (.+?)(?: (?:is|are) on `main`)?", status)
    if not waits:
        return False
    dependencies = re.split(r",\s*| and ", waits[1])
    return all(task in done for task in dependencies)


def task_rows(text):
    tables = task_list.parse(text)[1]
    rows = {}
    for line in tables["Open and running"].rows.values():
        number = task_list.number(line)
        if number:
            cells = task_list.cells(line)
            rows[number] = (cells[4].strip().replace("*", "").lower(), cells[5].strip())
    if not rows or task_list.DONE not in tables:
        raise ValueError("incomplete TASKS.md")
    return rows, task_list._done(tables)


@dataclass
class Entry:
    branch: str
    when: datetime | None
    source: str
    state: str = "unknown"
    run: str = ""
    failures: set = field(default_factory=set)
    marker: str = ""
    report: str = ""
    task: str = ""

    @property
    def number(self):
        return self.task or ci.task_of_branch(self.branch)


def read_file(folder, repo, sha, path):
    try:
        return git(folder, "show", f"{sha}:{path}")
    except subprocess.CalledProcessError:
        data = ci_precheck.gh_api(f"repos/{repo}/contents/{quote(path)}?ref={sha}", 8)
        if data["encoding"] != "base64":
            raise ValueError("incomplete file")
        return base64.b64decode(data["content"]).decode()


def handoff(entry, folder, repo, sha, brief, message):
    number = entry.number
    part = number[4:]
    base = "tasks/" + number[:4] + ("/" + part if part else "")
    marker = re.compile(r"(?im)^[#* _`-]*(READY FOR THE LEAD|WAITING FOR YOU|STOPPED)\b[^\n]*")
    matches = marker.findall(message)
    entry.marker = matches[-1].upper() if matches else ""
    if not number:
        return
    entry.report = "unknown"
    for filename in ("REPORT.md", "PROGRESS.md"):
        path = f"{base}/{filename}"
        try:
            content = read_file(folder, repo, sha, path)
        except ERRORS:
            continue
        if filename == "REPORT.md":
            entry.report = path
        matches = marker.findall(content)
        if not entry.marker and matches:
            entry.marker = (matches[-1] if filename == "REPORT.md" else matches[0]).upper()
        if entry.marker:
            break
    if entry.report == "unknown" and brief.startswith("tasks/") and brief.endswith(".md"):
        entry.report = "report unknown · " + brief
        try:
            content = read_file(folder, repo, sha, brief)
        except ERRORS:
            return
        # A shared brief can hold many independent reports. Never copy a sibling's sign-off.
        if re.search(rf"(?im)^#+ .*report.*\b{number}\b|^#+ {number}\b.*report", content):
            entry.report = brief
        if not entry.marker:
            signs = re.findall(rf"(?im)^[#* _`-]*(READY FOR THE LEAD|WAITING FOR YOU|STOPPED):[* ]*{number}\b", content)
            if signs:
                entry.marker = signs[-1].upper()
                entry.report = brief


def verified_jobs(run_id, repo):
    """The normal pager can return a short last page. Never prove a run with a partial list."""
    totals = set()

    def ask(path):
        data = ci_precheck.gh_api(path, 8)
        totals.add(data["total_count"])
        return data

    jobs = ci_precheck.run_jobs(ask, run_id, latest=True, repo=repo)
    if totals != {len(jobs)} or len({j["id"] for j in jobs}) != len(jobs):
        raise ValueError("partial jobs")
    return jobs


class Reader(train.Env):
    """Use the train's walk and red reader without printing GitHub errors (can include signed URLs)."""

    def _log_of(self, job):
        return ci._log(job["id"])

    def notes_of(self, job):
        try:
            return ci_precheck.gh_api(f"repos/{ci.REPO}/check-runs/{job['id']}/annotations?per_page=100", 8)
        except ERRORS:
            return []


def latest(runs):
    return max(runs, key=lambda r: (r["created_at"], r["id"]), default=None)


def runs_at(repo, sha, other):
    workflow = "" if other else f"workflows/{ci.WORKFLOW}/"
    data = ci_precheck.gh_api(f"repos/{repo}/actions/{workflow}runs?head_sha={sha}&per_page=20", 8)
    runs = data["workflow_runs"]
    if len(runs) != data["total_count"] or len({r["id"] for r in runs}) != len(runs):
        raise ValueError("partial runs")
    return [r for r in runs if r["head_sha"] == sha]


def check_run(entry, repo, sha, other, env, folder):
    """An identical commit's failure elsewhere is useful. Never borrow another branch's green."""
    for _ in range(10):
        runs = runs_at(repo, sha, other)
        own = [r for r in runs if r["head_branch"] == entry.branch]
        if other:
            workflows = sorted({r["workflow_id"] for r in own})
            newest = [latest(r for r in own if r["workflow_id"] == w) for w in workflows]
            entry.state = ", ".join(f"{r['name']} #{r['id']} {r['conclusion'] or r['status']}"
                                    for r in newest) or "no run"
            return
        run = latest(own)
        if run:
            break
        if entry.branch == "main":
            try:
                git(folder, "cat-file", "-e", sha)
            except subprocess.CalledProcessError:
                pass
            else:
                _, run = train._main_run(env, sha)
                if run:
                    break
                return
        alternate = latest(runs)
        if alternate and alternate.get("conclusion") == "failure":
            run = alternate
            break
        try:
            parent = git(folder, "rev-parse", "--verify", sha + "^1").strip()
            files = env.diff_files(parent, sha)
            if not files or not train._doc_only(files):
                entry.state = "no run"
                return
            sha = parent
        except subprocess.CalledProcessError:
            commit = ci_precheck.gh_api(f"repos/{repo}/commits/{sha}", 8)
            files = commit["files"]
            if commit["sha"] != sha or len(files) >= 300 or any(f.get("previous_filename") for f in files):
                return
            if not ci.commit_only_task_list(commit):
                entry.state = "no run"
                return
            sha = commit["parents"][0]["sha"]
    else:
        return
    entry.run = str(run["id"])
    if run["head_branch"] != entry.branch:
        entry.run += " on " + run["head_branch"]
    if run["status"] != "completed":
        if run["status"] in ("queued", "in_progress", "waiting", "pending", "requested"):
            entry.state = "running"
        return
    result = run["conclusion"]
    if result == "success":
        proven, why = ci_precheck.run_is_proven(run, verified_jobs(run["id"], repo))
        entry.state = "green" if proven else "unproven" if "proves nothing" in why else "unknown"
    elif result in ("failure", "timed_out"):
        entry.state = "red"
        log = env.failed_logs(run)
        names = {("realapp:" + train._realapp_key(x[8:])) if x.startswith("realapp:") else x
                 for x in train.failing_names(log)}
        entry.failures.update(train.failing_tests(names, log))
        if not entry.failures or train.UNREAD in log:
            entry.failures.add("unknown")
    elif result:
        entry.state = result


def owner(status):
    return re.search(r"waits? for (?:his|the owner)|with his ok|awaiting (?:his|the owner)", status)


def assignments(rows, refs):
    claimed = {b: ci.task_of_branch(b) for b in refs if ci.task_of_branch(b)}
    for number, (status, brief) in rows.items():
        branch = re.search(r"(?:claude|task)/[\w.-]+", status + " " + brief)
        if branch and branch[0] in refs:
            claimed.setdefault(branch[0], number)
    return claimed


def page(entries, rows, done, refs, now, notes, other=False):
    shared = defaultdict(list)
    for entry in entries:
        for test in entry.failures - {"unknown"}:
            shared[test].append(entry.branch)
    lines = []
    repeated = {test for test, branches in shared.items() if len(branches) > 1 or "main" in branches}
    if repeated:
        lines.append("Red for several or main")
        for test in sorted(repeated):
            lines.append(f"  {test} · {', '.join(sorted(shared[test]))}")
    lines.extend(notes)
    groups = defaultdict(list)
    existing = set(assignments(rows, refs).values())
    differences = defaultdict(set)
    if not other:
        for number in existing:
            if number in rows and startable(rows[number][0], done):
                differences["can start but branch exists"].add(number)
    if any(e.source == "commit" for e in entries):
        lines.append("Push time unknown where marked commit. Quiet time uses that date.")
    for entry in sorted(entries, key=lambda e: e.branch):
        number = entry.number
        status = rows.get(number, ("", ""))[0]
        if number and rows and not status and number not in done:
            differences["row unknown"].add(number)
        if status.startswith("running") and entry.marker:
            differences["running in list but has a handoff"].add(number)
        if "green" in status and entry.state == "red":
            differences["green in list but red"].add(number)
        if other:
            group = "Branches"
        elif entry.state == "red":
            group = "Red"
        elif entry.marker in ("STOPPED", "WAITING FOR YOU") or owner(status):
            group = "Waits for the owner"
        elif entry.marker or entry.state == "green" or (
                entry.report.endswith("REPORT.md") and entry.state != "running" and not status.startswith("running")):
            group = "To read"
        elif entry.when and now - entry.when >= timedelta(minutes=45) and entry.branch != "main":
            group = "Running, no push for 45 minutes"
        else:
            group = "Running"
        stamp = f"{entry.source} {entry.when:%m-%d %H:%M}Z" if entry.when else "time unknown"
        label = f"{number} {entry.branch}" if number and not other and number not in entry.branch else entry.branch
        detail = [label, stamp, entry.marker, entry.state + (" #" + entry.run if entry.run else "")]
        if entry.report:
            detail.append(entry.report)
        if entry.state == "red":
            detail.extend(sorted(entry.failures - repeated) if entry.failures else ["tests unknown"])
        line = " · ".join(x for x in detail if x)
        if entry.branch == "main" and not other:
            lines.append(line)
        else:
            groups[group].append(line)
    for number, (status, _) in rows.items():
        if number in existing:
            continue
        if status.startswith("running"):
            differences["running · branch unknown"].add(number)
        elif startable(status, done) and number not in done:
            groups["Can start now"].append(number)
    for reason, numbers in differences.items():
        groups["Rows and branches differ"].append(", ".join(sorted(numbers)) + " " + reason)
    for title in ("Branches", "To read", "Red", "Waits for the owner", "Running",
                  "Running, no push for 45 minutes", "Can start now", "Rows and branches differ"):
        if groups[title]:
            lines.append(title)
            lines.extend(["  " + ", ".join(groups[title])] if title == "Can start now" else
                         ["  " + line for line in groups[title]])
    return "\n".join(lines) or "No changes"


def snapshot(folder, repo, since, other=False):
    now = datetime.now(UTC)
    refs = heads(folder)
    rows, done, notes = {}, set(), []
    if not other:
        try:
            rows, done = task_rows(read_file(folder, repo, refs["main"], "TASKS.md"))
        except ERRORS:
            notes.append("TASKS.md unknown")
        try:
            texts = [read_file(folder, repo, refs["main"], f) for f in (train.TRAIN, train.MERGING, ci.QUEUE)]
            for line in train.describe_train(*texts):
                if line == "Last left:":
                    break
                notes.append(line)
        except ERRORS:
            notes.append("Train unknown")
    claimed = assignments(rows, refs)
    active = {b for b, n in claimed.items() if rows.get(n, ("",))[0].startswith("running")}
    if not other:
        active.add("main")
    messages = {}
    selected = changed(folder, repo, refs, since, active, messages)
    env = Reader(str(folder))

    def inspect(branch):
        entry = Entry(branch, *selected[branch], task=claimed.get(branch, ""))
        sha = refs[branch]
        # An unchanged running row still needs a quiet-time warning, not a replay of old CI.
        if entry.when is None:
            return entry
        if entry.when < since and branch != "main":
            entry.state = "before window"
            return entry
        if not other:
            try:
                message = messages.get(sha) or git(folder, "log", "-1", "--format=%B", sha)
            except ERRORS:
                try:
                    commit = ci_precheck.gh_api(f"repos/{repo}/commits/{sha}?per_page=1", 8)
                    message = commit["commit"]["message"] if commit["sha"] == sha else ""
                except ERRORS:
                    message = ""
            handoff(entry, folder, repo, sha, rows.get(entry.number, ("", ""))[1], message)
        try:
            check_run(entry, repo, sha, other, env, folder)
        except ERRORS:
            pass
        return entry

    with ThreadPoolExecutor(10) as pool:
        entries = list(pool.map(inspect, selected))
    try:
        final = heads(folder)
    except ERRORS:
        final = {}
        notes.append("Final branch check unknown")
    moved = {b for b in refs.keys() | final.keys() if refs.get(b) != final.get(b)}
    entries = [e for e in entries if e.branch not in moved]
    for branch in sorted(moved if final else selected):
        notes.append(f"{branch} · unknown (branch changed or unavailable)")
    if "main" in moved and not other:
        rows, done = {}, set()
        notes = [x for x in notes if "unknown" in x] + ["Train and TASKS.md unknown"]
    return page(entries, rows, done, refs.keys() | final.keys(), now, notes, other)


def clock(stage):
    path = Path(f"/tmp/lead-status-{os.getuid()}.clock")
    now = time.time()
    if stage == "end":
        steps = [line.split(" ", 1) for line in path.read_text().splitlines()]
        path.unlink()
        ends = [float(t) for t, _ in steps[1:]] + [now]
        return " · ".join(f"{name} {(end-float(start))/60:.1f} min" for (start, name), end in zip(steps, ends))
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "a") as out:
        print(now, stage, file=out)
    return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--since", type=instant, help="ISO date and time, default zone UTC")
    mode.add_argument("--clock", metavar="STAGE", help="start a stage, or end to print minutes")
    parser.add_argument("--repo", type=Path, help="another checkout, only its branches and runs")
    args = parser.parse_args()
    if args.clock is not None:
        if args.repo or not args.clock.strip() or not args.clock.isprintable():
            parser.error("use --clock with a single stage name only")
        try:
            result = clock(args.clock)
        except FileNotFoundError:
            parser.error("no clock started")
        if result:
            print(result)
        return
    folder = args.repo or Path(ci.ROOT)
    repo = ci.REPO
    try:
        if args.repo:
            url = git(folder, "remote", "get-url", "origin").strip()
            match = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
            if not match:
                parser.error("expected a GitHub origin")
            repo = match[1]
        print(snapshot(folder, repo, args.since, bool(args.repo)))
    except ERRORS:
        print("Branches and runs unknown")


if __name__ == "__main__":
    main()
