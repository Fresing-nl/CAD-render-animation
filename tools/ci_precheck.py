"""First job of the automatic tests (task 0036): cheap checks that fail in about a minute, and the plan for the run.

    python tools/ci_precheck.py                 # on a chat machine: the checks only (asks GitHub with `gh`)
    python tools/ci_precheck.py --github        # in the workflow: also decides the mode, writes $GITHUB_OUTPUT

Checks (each problem is printed with what to do; any problem fails the job and the rest of the run is skipped):
  - the version in fresing_render/__init__.py and blender_manifest.toml agree;
  - a branch / pull request that raised the version: it is newer than the version on `main` and every release,
    and CHANGELOG.md has its heading ("someone took your version number: merge main and renumber to …");
    on `main`: a version without a release has its CHANGELOG heading;
  - every real-app script's META can be read (tools/ci_real_app.py), and no PC-check line or tour stop vanished since
    the branch left main without an entry in tools/pccheck_removed.txt (task 0585a: no counts to raise);
  - the plan covers everything (task 0583a, tools/ci_layout.py `cover_problems`): every tests/test_*.py file, every
    real-app test, every PC-check Full and Heavy line and every test tour stop is in exactly one piece;
  - TASKS.md parses (every table row has its columns, no task number twice in the open list).

Mode of the run (output `mode`):
  reuse  a push to main whose git tree already has a green run (typically: the branch was fast-forwarded to
         `main` after its run went green): no tests; the release jobs use that run's installer files.
  docs   the push changes only documentation (docs/, CHANGELOG.md, CLAUDE.md, README.md, TASKS.md, tasks/) and at
         most the version line of the two version files, compared with a commit whose run is green: the build job with
         the tooltip check, the guide and their tests; no full suite, no real app, no Windows install.
  lane   (task 0171) a branch push whose version is not raised yet (the task is still being built; CLAUDE.md: the
         version is taken last) and whose changed files (against where it left main) are named by tests: only those
         tests' jobs (`ci_groups.lane_plan`, packed by tools/ci_layout.py), plus the build and the Windows parts u / i / p
         when Windows code changed. A shared
         file, a file no test names, a raised version, `main`, a pull request, "[full run]" or "[release rehearsal]"
         in the commit message → full. A lane run proves nothing (its verdict job says "lane run"): never the basis of
         a docs or reuse run.
  catchup (task 0383) a branch push whose newest commit G with a proven green run (a full run – "[full run]" while the
         version is not raised – or a catch-up / docs run on top of one) is followed only by a merge of main and the
         version lines, version stamps (a tour set's changed=, a function's since= … set to this version), the
         CHANGELOG heading and documents: the tree equals the clean merge of G and main apart from those
         (`git merge-tree`). Runs the tests that name a file main brought since it parted from G (a lane plan of
         those files: a shared one → full), the tests that name the branch's own files, and the build. Proves the
         tree like a full run (a reuse on main takes it). "[full run]" in the commit message → full.
  stale  (task 0383) a branch push whose branch has moved on to a commit that starts its own run (it changes more
         than the task list): the precheck cancels its own run before any test job starts. Never on main (a main
         run publishes its version).
  full   everything else: all tests.

Jobs (task 0583a): tools/ci_layout.py packs the run into jobs of about TARGET_MIN minutes by the recorded times
(tools/ci_layout_times.json, tools/ci_times.json): pytest files (pytest-xdist, 4 workers), real-app tests, pieces of the
PC check (Full, Heavy) and the test tour, and the Windows parts u (update), i (install …), p1 … (PC check Full), b1 …
(Heavy). Lane and catch-up runs are packed the same way from the tests they pick. The precheck prints each job's
planned minutes (`PLAN_MINUTES`: tools/ci_status.py flags a job SLOW against them).

Width (task 0400; task 0583a – GitHub Enterprise, SLOTS jobs at once since 10 Dec 2026): GitHub hands its runners to
waiting jobs in about the order they were queued, with no priority. A run on the merge path – on main, the catch-up or
full run of the task that holds the version claim (tasks/MERGING.md on main), a run started by hand – runs every job at
once. Every other run (work in progress: lane runs, a branch's [full run], a pull request) also gets all its jobs at
once when that many slots are free beyond the reserve (MERGE_RESERVE while a claim is held, IDLE_RESERVE when none);
else what is free, at least WIP_MIN (output `par`, the matrices' `max-parallel`). Busy = the jobs on a runner in the
organization's other runs now, plus the jobs that will take one next. Task 0653: the slots are measured at every
precheck – when jobs that nothing of ours holds back (a precheck, a build, a verdict, a job of main, of a run started by
hand, of the claim holder's run or of another repository) have waited over WAIT_SEEN_S for a runner, the number running
is the ceiling GitHub gives now (at least CEILING_FLOOR) and work in progress is sized against it; none waiting = SLOTS.
Task 0752: GitHub lists a matrix job held back by its run's max-parallel as `queued` from the moment the matrix opened
(created = started, no runner) – such a job (a work-in-progress run's matrix job queued over WAIT_SEEN_S) is "held back
by us": never evidence of a ceiling and not busy (it takes a runner only when one of its own run's jobs ends). Counting
them made each narrow run make the next one narrow (15 Dec evening: branch runs 75 – 110 min). Nothing is stored: the
day GitHub lifts its limit, the next run goes full width. The merge path is never narrowed. Every run's summary says it
("Jobs at once": on a runner · waiting for GitHub · held back by us). (Task 0466's helper runs, which widened a narrow run later, are gone since task 0583a: with 500 slots a
run starts wide.)

Warnings (task 0400; in the run summary and as annotations, never a failure):
  - "[full run]" where a catch-up would do (nothing of the branch's own changed since its green full run), and a
    branch's second or later "[full run]" (CLAUDE.md: one at the end, a second only after a red one);
  - a catch-up of a branch that does not hold the version claim;
  - the task holding the claim has had a green run for more than 20 min and main does not have it (any run, main too).

Time (task 0909: on 25 Dec 2026 a train's precheck was cut off at its 10 minutes – working out a catch-up's tests and
asking GitHub job page by job page): the log gets a line per part as soon as it is done, and at the end the number of
questions to GitHub and the slowest. Every question has a time limit (CALL_LIMIT); the parts have budgets: DECIDE_LIMIT for
the mode, COUNT_LIMIT for counting the slots – which only sizes a run, so what is not read by then is left out and said –,
AFTER_LIMIT for the warnings. The checks run side by side, the pages of a run's jobs and the open runs too, and nothing
is asked twice. A run on the merge path takes every job, so it does not count at all. Only the wait for a docs run that
is still going (WAIT_LIMIT) can take longer: it saves a full run.
"""

from __future__ import annotations

import argparse
import ast
import concurrent.futures as futures
import contextlib
import glob
import json
import multiprocessing
import os
import re
import subprocess
import threading
import time
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from fresing_render.core import repo as _repo  # noqa: E402  (task 0384: one place for the address)

REPO = os.environ.get("GITHUB_REPOSITORY") or _repo.REPO
WORKFLOW = "tests.yml"
INIT = "fresing_render/__init__.py"
MANIFEST = "fresing_render/blender_manifest.toml"
VERSION_FILES = (INIT, MANIFEST)
DOC_PREFIXES = ("docs/", "tasks/", "site/",       # site/: the landing page (task 0047)
                "changes/",                         # task 0584c: What's new fragments, turned into CHANGELOG at land
                ".github/ISSUE_TEMPLATE/")        # the issue forms (task 0205)
DOC_FILES = ("CHANGELOG.md", "CLAUDE.md", "README.md", "TASKS.md", "tools/build_site.py", "tests/test_site.py",
             "LICENSE", "THIRD-PARTY-NOTICES.md", "SECURITY.md", "CONTRIBUTING.md")      # repository basics (task 0205)
TASK_LIST_ONLY = ("TASKS.md", "tasks/")
# Jobs that must all be green in a run before its tree counts as proven (new and old workflow names).
BUILD_JOB = "Build the Windows installer zip"
VERDICT_JOB = "Tests - verdict"
OLD_FULL_JOBS = ("Linux - test suite", "Linux - real app", "Windows - install")
ARTIFACTS = ("windows-installer", "windows-installer-old", "update-listing")
ZERO = "0" * 40


# ---------------------------------------------------------------------------------------------- helpers

def git(*args, check: bool = False) -> str:
    r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip() if r.returncode == 0 else ""


CALL_LIMIT = 45                   # s: one question to GitHub (it gives up on its own side after ~10 s)
DECIDE_LIMIT = 150                # s: all questions that decide the mode (without the wait for a docs run)
COUNT_LIMIT = 45                  # s: counting the slots, all of it
AFTER_LIMIT = 20                  # s: the questions behind the warnings
AT_ONCE = 12                      # questions to GitHub at the same time


class NoAnswer(RuntimeError):
    """GitHub did not answer in time (or there was no time left to ask): not the same as an answer that says no."""


def gh_api(path: str, limit: float | None = None):
    limit = CALL_LIMIT if limit is None else limit
    try:
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=limit)
    except subprocess.TimeoutExpired:
        raise NoAnswer(f"gh api {path}: no answer in {limit:.0f} s") from None
    if r.returncode != 0:
        raise RuntimeError(f"gh api {path}: {r.stderr.strip() or r.stdout.strip()}")
    return json.loads(r.stdout)


class Asker:
    """Task 0909: the questions of one precheck to GitHub (called like ``gh_api``, from any thread): at most AT_ONCE at
    the same time, none longer than CALL_LIMIT, none after the part's budget is used up (a RuntimeError, like an answer
    that failed), none asked twice – an answer is kept until ``again``. ``part(seconds)``: the same questions and
    answers with a budget of its own for the next part."""

    def __init__(self, seconds: float, ask=None, _of: "Asker | None" = None):
        self.until = time.monotonic() + seconds
        self.ask = ask or (lambda path, limit: gh_api(path, limit))
        self.calls: list = _of.calls if _of else []             # (seconds, path, answered)
        self.round: list = _of.round if _of else [{}]          # [the answers kept], one for all parts
        self.gate = _of.gate if _of else threading.BoundedSemaphore(AT_ONCE)

    def part(self, seconds: float) -> "Asker":
        return Asker(seconds, self.ask, self)

    def left(self) -> float:
        return self.until - time.monotonic()

    def again(self, waited: float = 0.0) -> None:
        """Ask anew from here on (a run waited for); the wait itself is not taken off the budget. A new dict, not an
        emptied one: a question still under way puts its answer, from before the wait, with the old ones."""
        self.round[0] = {}
        self.until += waited

    def __call__(self, path: str):
        key = path.replace("&filter=latest", "")                # GitHub's default: the same answer
        kept = self.round[0]
        if key in kept:
            return kept[key]
        if not self.gate.acquire(timeout=max(0.0, self.left())):
            raise NoAnswer(f"gh api {path}: not asked, the time for it is used up")
        try:
            left = self.left()
            if left <= 0:
                raise NoAnswer(f"gh api {path}: not asked, the time for it is used up")
            t0, ok = time.monotonic(), False
            try:
                got = self.ask(path, min(CALL_LIMIT, left))
                ok = True
            finally:
                self.calls.append((time.monotonic() - t0, path, ok))
        finally:
            self.gate.release()
        kept[key] = got
        return got


def _left(api) -> float:
    """Seconds an ``Asker`` still has; a plain function (the tests, other tools) has no limit."""
    return api.left() if isinstance(api, Asker) else float("inf")


class Clock:
    """Task 0909: how long each part of the precheck took – a line in the log as soon as a part is done, so a precheck
    that is cut off still says how far it came."""

    def __init__(self):
        self.t0 = time.monotonic()
        self.rows: list = []                                    # (part, seconds)

    def add(self, name: str, seconds: float) -> None:
        self.rows.append((name, seconds))
        print(f"time {time.monotonic() - self.t0:6.1f} s | {seconds:6.1f} s  {name}", flush=True)

    @contextlib.contextmanager
    def part(self, name: str):
        t0 = time.monotonic()
        try:
            yield
        finally:
            self.add(name, time.monotonic() - t0)

    def summary(self, calls: list) -> str:
        big = [f"{n} {s:.0f}" for n, s in self.rows if s >= 1]
        out = f"{time.monotonic() - self.t0:.0f} s ({', '.join(big) or 'every part under 1'})"
        if calls:
            bad = sum(not ok for _s, _p, ok in calls)
            s, path, _ok = max(calls, key=lambda c: c[0])
            out += (f"; {len(calls)} questions to GitHub, {sum(c[0] for c in calls):.0f} s of answers"
                    + (f", {bad} without an answer" if bad else "")
                    + f", the slowest {s:.1f} s ({path.replace(f'repos/{REPO}/', '').split('?')[0]})")
        return out


JOBS_PAGE = 50                    # jobs per page of the GitHub API (task 0583d: 100 gave HTTP 502)
PAGES_AT_ONCE = 6                 # pages of one run asked side by side (task 0909)


def run_jobs(api, run_id, latest: bool = False, repo: str | None = None) -> list:
    """Every job of a run, page by page (task 0583d: a full run has more than 100 jobs – the first page alone missed
    the verdict and the build). 50 a page: GitHub answered 100 a page of a ~125-job run with "502 Server Error"
    every time (10 Dec 2026); a page that fails is asked twice more. Task 0909: the first page says how many there are;
    the others are asked side by side and read in their order, by the same rules as one after the other."""
    def ask(page: int) -> dict:
        q = f"per_page={JOBS_PAGE}&page={page}" + ("&filter=latest" if latest else "")
        for tries in range(3):
            try:
                return api(f"repos/{repo or REPO}/actions/runs/{run_id}/jobs?{q}")
            except RuntimeError:
                pause = 3 * (tries + 1)
                if tries == 2 or _left(api) <= pause or over.is_set():
                    raise
                time.sleep(pause)
                if over.is_set():                               # the list ended meanwhile: nobody waits for this page
                    raise

    over = threading.Event()
    out, page, early, pool = [], 1, {}, None
    try:
        while True:
            data = early.pop(page).result() if page in early else ask(page)
            got = data.get("jobs") or []
            out += got
            total = data.get("total_count")
            if len(got) < JOBS_PAGE or (total is not None and len(out) >= total) or page >= 40:
                return out
            if pool is None and isinstance(total, int):
                last = min(40, -(-total // JOBS_PAGE))
                if last > 2:                                    # one more page needs no threads
                    pool = futures.ThreadPoolExecutor(PAGES_AT_ONCE)
                    early = {p: pool.submit(ask, p) for p in range(2, last + 1)}
            page += 1
    finally:
        over.set()
        if pool:
            pool.shutdown(wait=False, cancel_futures=True)


def vtuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v.split("-", 1)[0])[:3])


def next_version(v: str) -> str:
    a = list(vtuple(v)) + [0, 0, 0]
    return f"{a[0]}.{a[1]}.{a[2] + 1}"


def init_version(text: str) -> str:
    m = re.search(r'(?m)^__version__\s*=\s*"([^"]+)"', text)
    return m.group(1) if m else ""


def manifest_version(text: str) -> str:
    m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
    return m.group(1) if m else ""


def changelog_versions(text: str) -> list[str]:
    from fresing_render.core import updates
    return [e["version"] for e in updates.parse_changelog(text)]


def read(rel: str) -> str:
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def version_at(commit: str) -> str:
    """The manifest version at a commit ('' when it cannot be read)."""
    return manifest_version(git("show", f"{commit}:{MANIFEST}")) if commit else ""


# ---------------------------------------------------------------------------------------------- checks

def check_versions(init_v: str, manifest_v: str, changelog: list[str], *, on_main: bool, main_v: str,
                   base_v: str, released: set[str]) -> tuple[list[str], list[str]]:
    """Returns (problems, notes). base_v: the version where this branch left main (merge-base)."""
    problems, notes = [], []
    if not init_v or not manifest_v:
        return [f"cannot read the version from {INIT} or {MANIFEST}"], notes
    if init_v != manifest_v:
        problems.append(f"version clash inside this commit: {INIT} says {init_v}, {MANIFEST} says {manifest_v} – "
                        "set both to the same number")
        return problems, notes
    v = manifest_v
    newest = max([main_v] + sorted(released, key=vtuple), key=lambda x: vtuple(x) if x else ())
    if on_main:
        if v in released:
            notes.append(f"version {v} is released already: nothing new to publish")
        elif v not in changelog:
            problems.append(f"CHANGELOG.md has no heading for {v}: add '## {v} – <date> – <title>' at the top")
        return problems, notes
    if base_v and v == base_v:
        notes.append(f"version {v} not raised on this branch (fine until the branch is finished)")
        return problems, notes
    if vtuple(v) <= vtuple(newest) or v in released:
        problems.append(f"someone took your version number: {v} is not newer than {newest} "
                        f"(on main or released). Merge main and renumber to {next_version(newest)} "
                        "(both version files and the CHANGELOG heading)")
    elif v not in changelog:
        problems.append(f"CHANGELOG.md has no heading for {v}: add '## {v} – <date> – <title>' at the top")
    else:
        notes.append(f"version {v} (main has {main_v or '?'}, newest release {newest})")
    return problems, notes


def full_pccheck_lines(src: str, mode: str = "F") -> int:
    """Number of PC check lines that run in a mode ("F" Full, "H" Heavy; the default is modes=(F,))."""
    import ci_pccheck_lines
    return len(ci_pccheck_lines.line_ids([("src", src)], mode))


def check_counts(base: str | None = None) -> list[str]:
    """Task 0585a: no count to raise. Every real-app script's META can be read and names a key of its own
    (``ci_real_app.META_PROBLEMS``); and no PC-check line (Full, Heavy) or tour stop that the code declared at ``base``
    (where the branch left main) is gone now unless ``tools/pccheck_removed.txt`` names it."""
    import ci_pccheck_lines
    import ci_real_app
    problems = [f"real-app tests: {p}" for p in ci_real_app.META_PROBLEMS]
    if base:
        before = ci_pccheck_lines.declared(base)
        if before:
            gone = ci_pccheck_lines.dropped(before, ci_pccheck_lines.declared(), ci_pccheck_lines.removed())
            if gone:
                problems.append(f"{len(gone)} PC-check / tour line(s) are gone since main: {', '.join(gone[:12])}"
                                f"{' …' if len(gone) > 12 else ''}. Put them back, or, when taking them out is meant, add "
                                "each id on a line of its own to tools/pccheck_removed.txt")
    return problems


def check_groups() -> list[str]:
    """Task 0583a: the full plan names every test file, real-app test, PC-check Full / Heavy line and tour stop exactly
    once (tools/ci_layout.py `cover_problems`); XDIST_PLAIN names test files that exist; WINDOWS_SKIPS names lines."""
    import ci_groups
    import ci_layout
    import ci_pccheck_lines
    problems = [f"tools/ci_pccheck_lines.py: {p}" for p in ci_pccheck_lines.problems()]
    gone = sorted(set(ci_layout.XDIST_PLAIN) - set(ci_groups.test_files()))
    if gone:
        problems.append(f"XDIST_PLAIN in tools/ci_layout.py names test files that do not exist: {', '.join(gone)}")
    try:
        plan = ci_layout.plan()
    except Exception as exc:                      # a broken planner fails the run with its reason
        return problems + [f"tools/ci_layout.py could not plan the run: {type(exc).__name__}: {exc}"]
    problems += [f"the plan (tools/ci_layout.py): {p}" for p in ci_layout.cover_problems(plan)]
    return problems


def check_functions() -> list[str]:
    """The function list (task 0124): every tour stop, Full PC-check line and guide section named, every entry linked."""
    from fresing_render.core import functions
    return [f"function list: {p}" for p in functions.problems(**functions.read_repo(ROOT))]


def check_compat(root: str = ROOT) -> list[str]:
    """Task 0352: the upgrade chain is sound, and from the baseline on every format number from the baseline to FORMAT
    has its kept test project (tests/data/compat/format_<n>/summary.json) and its chain step."""
    from fresing_render.core import compat
    problems = [f"core/compat.py: {p}" for p in compat.chain_problems()]
    kept = os.path.join(root, "tests", "data", "compat")
    for d in sorted(glob.glob(os.path.join(kept, "format_*"))):
        n = os.path.basename(d)[len("format_"):]
        if not n.isdigit() or int(n) > compat.FORMAT:
            problems.append(f"tests/data/compat/{os.path.basename(d)}/ is above FORMAT ({compat.FORMAT}) or not a "
                            "number: a kept test project is never above the app's format")
    if compat.BASELINE_FORMAT is not None:
        for n in range(compat.BASELINE_FORMAT, compat.FORMAT + 1):
            d = os.path.join(kept, f"format_{n}")
            how = ("run tools/make_compat_project.py tests/data/compat in the version that raised it and commit the "
                   "folder (tests/data/compat/README.md)")
            try:
                with open(os.path.join(d, "summary.json"), encoding="utf-8") as fh:
                    summary = json.load(fh)
            except (OSError, ValueError):
                problems.append(f"FORMAT is {compat.FORMAT} but tests/data/compat/format_{n}/summary.json is missing "
                                f"or unreadable: {how}")
                continue
            if summary.get("format") != n:
                problems.append(f"tests/data/compat/format_{n}/summary.json says format {summary.get('format')!r}: "
                                f"{how}")
            names = list((summary.get("projects") or {}))
            lost = [x for x in names if not os.path.isfile(os.path.join(d, f"{x}.blend"))]
            if not names or lost:
                problems.append(f"tests/data/compat/format_{n}/ lacks its projects ({', '.join(lost) or 'none'}): "
                                f"{how}")
    return problems


def check_tour_versions(version: str, *, raised: bool, main_ref: str = "origin/main") -> tuple[list[str], list[str]]:
    """Task 0199: a test tour set that changed on this branch has its changed= (added= when new) raised to the
    branch's version, every stop has since=, tests/data/tour_versions.json matches (tools/tour_versions.py)."""
    import tour_versions
    main_text = git("show", f"{main_ref}:{tour_versions.RECORD}")
    main_record = tour_versions.read_record(main_text) if main_text.strip() else None
    try:
        with open(os.path.join(ROOT, tour_versions.RECORD), encoding="utf-8") as fh:
            record = tour_versions.read_record(fh.read())
    except OSError:
        record = {}
    return tour_versions.check(tour_versions.current(ROOT), record, main_record, version=version, raised=raised)


def check_next(landed: bool, root: str = ROOT) -> tuple[list[str], list[str]]:
    """Task 0584c: on main and on a push that raised the version, no ``"next"`` stamp and no ``changes/`` file is left
    (``tools/stamps.py --land`` writes them) – the backstop also finds a ``"next"`` outside the calls the land step
    knows, anywhere under fresing_render/; on a branch still being built they are what it should have (a note). A
    ``changes/`` file that cannot be read is a problem everywhere."""
    import stamps
    problems = stamps.fragment_problems(root)
    left = stamps.next_problems(root)
    if landed:
        return problems + [f"{x} – run python3 tools/stamps.py --land" for x in left], []
    notes = []
    if left:
        notes.append(f"{len(left)} \"next\" stamp(s) / changes/ file(s): tools/stamps.py --land writes the version "
                     "after the claim")
    if not stamps.fragment_files(root):
        notes.append("no changes/<task>.md yet: a task with a version writes its What's new lines there before the "
                     "claim (changes/README.md)")
    return problems, notes


CLAUDE_KB = 90          # task 0880a: every session reads CLAUDE.md before it does anything


def claude_note(size: int) -> list[str]:
    """Never red (two tasks together may pass the mark): a note when ``CLAUDE.md`` has grown past its aim."""
    if size <= CLAUDE_KB * 1000:
        return []
    return [f"CLAUDE.md is {size / 1000:.0f} KB, the aim is under {CLAUDE_KB}: notes on modules and lessons go into "
            "tasks/layout/<task>.md, what only some tasks need into docs/dev/"]


def check_tasks(text: str) -> list[str]:
    """TASKS.md: every table has rows with as many cells as its header; no task number twice in a table."""
    import ci_status
    problems = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|\s*-", lines[i + 1]):
            ncol = len(_cells(lines[i]))
            seen = set()
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                cells = _cells(lines[j])
                if len(cells) != ncol:
                    problems.append(f"TASKS.md line {j + 1}: {len(cells)} cells, the table has {ncol} – "
                                    "a '|' too many or too few")
                num = cells[0].strip() if cells else ""
                if re.fullmatch(ci_status.TASK_NO, num):     # task 0654: 0585d3 too
                    if num in seen:
                        problems.append(f"TASKS.md line {j + 1}: task {num} appears twice in the same table")
                    seen.add(num)
                j += 1
            i = j
        else:
            i += 1
    return problems


def _cells(row: str) -> list[str]:
    row = row.strip()
    row = row[1:] if row.startswith("|") else row
    row = row[:-1] if row.endswith("|") else row
    return re.split(r"(?<!\\)\|", row)


# ---------------------------------------------------------------------------------------------- the mode

def is_doc_path(path: str) -> bool:
    return path in DOC_FILES or path.startswith(DOC_PREFIXES)


def only_version_line(diff: str) -> bool:
    """A -U0 diff of a version file changes only the version line."""
    changed = [ln for ln in diff.splitlines()
               if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    return bool(changed) and all(re.match(r'^[+-]\s*(__version__|version)\s*=\s*"[^"]*"\s*$', ln) for ln in changed)


def docs_only(files: list[str], diff_of) -> bool:
    """True when every changed file is documentation, or a version file with only its version line changed."""
    if not files:
        return False
    for f in files:
        if is_doc_path(f):
            continue
        if f in VERSION_FILES and only_version_line(diff_of(f)):
            continue
        return False
    return True


def run_is_proven(run: dict, jobs: list[dict]) -> tuple[bool, str]:
    """A finished run whose tests all passed: the new workflow's verdict job and build, or the old workflow's jobs."""
    if run.get("status") != "completed" or run.get("conclusion") != "success":
        return False, f"run {run.get('id')} is not green"
    by_name = {}
    for j in jobs:
        by_name.setdefault(j["name"], []).append(j)
    ok = lambda name: [j for n, js in by_name.items() if n.startswith(name) for j in js]  # noqa: E731
    build = ok(BUILD_JOB)
    if not build or any(j["conclusion"] != "success" for j in build):
        return False, f"run {run.get('id')}: the build job did not run green"
    verdict = ok(VERDICT_JOB)
    if any(LANE_MARK in j["name"] for j in verdict):
        return False, f"run {run.get('id')} was a lane run (only some tests): it proves nothing"
    if any(HELPER_MARK in j["name"] for j in verdict):
        return False, f"run {run.get('id')} was a helper run (some groups of another run): it proves nothing by itself"
    if verdict:
        if any(j["conclusion"] != "success" for j in verdict):
            return False, f"run {run.get('id')}: the verdict job is not green"
        return True, f"run {run.get('id')} green"
    for name in OLD_FULL_JOBS:
        js = ok(name)
        if not js or any(j["conclusion"] != "success" for j in js):
            return False, f"run {run.get('id')}: '{name}' not green"
    return True, f"run {run.get('id')} green (workflow before task 0036)"


def find_proven_run(tree: str, own_run: str, api=gh_api) -> tuple[dict | None, str]:
    """The newest green run (any branch) of a commit with this git tree, with its installer files still kept."""
    runs = api(f"repos/{REPO}/actions/workflows/{WORKFLOW}/runs?status=success&per_page=100")["workflow_runs"]
    why = "no green run with this tree"
    for run in sorted(runs, key=lambda r: r["created_at"], reverse=True):
        if str(run["id"]) == str(own_run) or (run.get("head_commit") or {}).get("tree_id") != tree:
            continue
        jobs = run_jobs(api, run['id'])
        ok, why = run_is_proven(run, jobs)
        if not ok:
            continue
        arts = api(f"repos/{REPO}/actions/runs/{run['id']}/artifacts?per_page=100")["artifacts"]
        have = {a["name"] for a in arts if not a.get("expired")}
        if not set(ARTIFACTS) <= have:
            why = f"run {run['id']} is green but its installer files are gone (kept 7 days)"
            continue
        return run, why
    return None, why


def runs_of(sha: str, api=gh_api) -> list[dict]:
    """Every run of this workflow on exactly this commit (any branch, any state)."""
    runs = api(f"repos/{REPO}/actions/workflows/{WORKFLOW}/runs?head_sha={sha}&per_page=20")
    return [r for r in runs["workflow_runs"] if r["head_sha"] == sha]


# Task 0170: the commits whose green run may stand for this push. A task's last push to main is often "merge main
# + report" on top of a branch commit that already ran green, while main moved only by task-list pushes. The old
# rule walked main's first parents only and found main's green commit from before the task: "code changed".
CANDIDATES = 40            # newest commits of the push (every parent) that are looked at
API_CHECKS = 12            # at most this many candidates (with a documents-only diff) asked about their runs
WAIT_LIMIT = 6 * 60        # s: a candidate's docs run that is still going is waited for this long (a docs run: ~3 min)
WAIT_STEP = 30
TEST_JOBS = ("Linux - test suite", "Linux - real app", "Windows - install", "Linux - make the demo")
LANE_MARK = "lane run"     # in the verdict job's name of a lane run: such a run proves nothing (task 0171)
HELPER_MARK = "helper run" # task 0466 (until 0583a): a helper run's verdict name – such an old run proves nothing
FULL_WORDS = ("[full run]", "[release rehearsal]")
CATCHUP_FULL_WORDS = ("[full run]",)     # a rehearsal may be a catch-up: its build is what the release takes


def candidates(sha: str, before: str, base: str, depth: int = 10) -> list[str]:
    """Commits that may have run green, nearest first: those the push brings (every parent, newest first),
    then base and its first parents. sha itself is left out (its run is this one)."""
    out = []
    if before:
        out += git("rev-list", "--topo-order", f"--max-count={CANDIDATES}", sha, f"^{before}").split()
    c = base
    for _ in range(depth):
        if not c:
            break
        out.append(c)
        c = git("rev-parse", "--verify", "-q", f"{c}^")
    seen, res = {sha}, []
    for c in out:
        if c and c not in seen:
            seen.add(c)
            res.append(c)
    return res


def changed_files(a: str, b: str) -> list[str]:
    return git("diff", "--name-only", a, b).splitlines()


def is_docs_run(jobs: list[dict]) -> bool:
    """A run still going whose precheck chose docs: its test jobs are skipped (or not made), its build is not."""
    pre = [j for j in jobs if j["name"].startswith("Precheck")]
    if not pre or pre[0].get("conclusion") != "success":
        return False
    tests = [j for j in jobs if j["name"].startswith(TEST_JOBS)]
    build = [j for j in jobs if j["name"].startswith(BUILD_JOB)]
    return bool(build) and all(j.get("conclusion") == "skipped" for j in tests) \
        and all(j.get("conclusion") != "skipped" for j in build)


def proven_state(sha: str, api=gh_api) -> tuple[str, str]:
    """('proven' | 'running' | 'no', why) for the runs of one commit. Only a finished run with build + verdict green
    proves it (a reuse run has no build: it counts through the commit whose run it reused). 'running' only for a
    docs run still going (worth a short wait); a full run still going is not waited for."""
    runs = runs_of(sha, api)
    if not runs:
        return "no", "no run"
    why, running = "", False
    for run in sorted(runs, key=lambda r: r.get("created_at", ""), reverse=True):
        jobs = run_jobs(api, run['id'])
        if run.get("status") == "completed":
            ok, w = run_is_proven(run, jobs)
            if ok:
                return "proven", w
            why = why or (f"run {run['id']} {run.get('conclusion')}" if run.get("conclusion") != "success" else w)
        elif is_docs_run(jobs):
            running = True
            why = f"run {run['id']} (docs) still going"
        else:
            why = why or f"run {run['id']} still going (not a short docs run: not waited for)"
    return ("running" if running else "no"), why


def docs_basis(sha: str, cands: list[str], api=gh_api, sleep=time.sleep, wait: float = WAIT_LIMIT) \
        -> tuple[str, list[str], list[str]]:
    """The nearest candidate with a proven green run and only documentation/version lines changed from it to sha:
    (commit, its changed files, notes). ('', [], notes) when none."""
    notes, pending, asked = [], [], 0
    for c in cands:
        files = changed_files(c, sha)
        if not docs_only(files, lambda f, c=c: git("diff", "-U0", c, sha, "--", f)):
            continue
        if asked >= API_CHECKS:
            notes.append(f"stopped after {API_CHECKS} commits with a documents-only difference")
            break
        asked += 1
        state, why = proven_state(c, api)
        if state == "proven":
            return c, files, notes
        notes.append(f"{c[:7]}: {why}")
        if state == "running":
            pending.append((c, files))
    waited = 0.0
    while pending and waited < wait:
        sleep(WAIT_STEP)
        waited += WAIT_STEP
        if isinstance(api, Asker):
            api.again(WAIT_STEP)                       # task 0909: a new answer, and the wait is not the questions' time
        still = []
        for c, files in pending:
            state, why = proven_state(c, api)
            if state == "proven":
                notes.append(f"waited {waited:.0f} s for {c[:7]}'s run")
                return c, files, notes
            if state == "running":
                still.append((c, files))
            else:
                notes.append(f"{c[:7]} after waiting: {why}")
        pending = still
    if pending:
        notes.append(f"stopped waiting after {wait:.0f} s")
    return "", [], notes


def lane_base(sha: str) -> str:
    """Where the branch left main (merge-base with origin/main, or a local main)."""
    for ref in ("origin/main", "main"):
        if git("rev-parse", "--verify", "-q", ref):
            mb = git("merge-base", sha, ref)
            if mb:
                return mb
    return ""


def lane_decision(event: str, ref: str, sha: str, message: str | None = None) -> tuple[dict | None, str]:
    """(plan, why) for a lane run (task 0171), or (None, why not)."""
    if event != "push" or ref == "refs/heads/main":
        return None, "main or a pull request"
    message = git("log", "-1", "--format=%B", sha) if message is None else message
    word = next((w for w in FULL_WORDS if w in message), "")
    if word:
        return None, f"'{word}' in the commit message"
    mb = lane_base(sha)
    if not mb or mb == sha:
        return None, "no commit of main to compare with"
    v_here, v_base = version_at(sha), version_at(mb)
    if not v_here or v_here != v_base:
        return None, f"version raised ({v_base or '?'} → {v_here or '?'}): the full run that comes with the version"
    import ci_groups
    files = changed_files(mb, sha)
    plan = ci_groups.lane_plan(files, ROOT, diff_of=lambda f: git("diff", "-U0", mb, sha, "--", f))
    if plan["full"]:
        return None, "; ".join(plan["why"][:4]) + (" …" if len(plan["why"]) > 4 else "")
    return plan, (f"version {v_here} not raised yet (a task still being built): only the tests of the "
                  f"{len(files)} changed files since {mb[:7]} on main")


# ---------------------------------------------------------------------------------------------- catch-up (task 0383)

STAMP = re.compile(r"\d+\.\d+\.\d+")
EMPTY_STAMP = re.compile(r'(?<=since=")(?=")|(?<=added=")(?=")|(?<=changed=")(?=")')
NEXT_STAMP = re.compile(r'(?<=["\'])next(?=["\'])')      # task 0584c: "next" -> the version at land
INSERTED = r'(?:, (?:changed|added)="{v}"|(?:changed|added)="{v}", )'   # task 0584c: a tour set's changed= / added=
                                                                         # inserted by the land step
# Files the precheck itself checks against the tree (tools/tour_versions.py): any change to them is checked above.
PRECHECKED = {"tests/data/tour_versions.json"}


def stamps_only(old: str, new: str, version: str) -> bool:
    """True when ``new`` differs from ``old`` only by version stamps set to ``version``: every changed line is a line of
    ``old`` in which some version numbers (or an empty since= / added= / changed=) became ``version`` – a test tour
    set's ``changed="0.2.277"``, a function's ``since=``, a PC-check line's version. No line added or taken away."""
    if not version or old == new:
        return old == new
    a, b = old.splitlines(), new.splitlines()
    # Task 0464: line by line, not difflib – no line is added or taken away, so the lines pair up by their place, and
    # difflib took minutes on a merge train's big changed files (test STEP files): the precheck hit its 10-min limit.
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x != y:
            if version not in y:
                return False
            if len(re.findall(INSERTED.format(v=re.escape(version)), y)) == 1 \
                    and re.sub(INSERTED.format(v=re.escape(version)), "", y, count=1) == x:
                continue
            parts, pos = [], 0
            for m in sorted(list(STAMP.finditer(x)) + list(EMPTY_STAMP.finditer(x)) + list(NEXT_STAMP.finditer(x)),
                            key=lambda m: m.start()):
                parts += [re.escape(x[pos:m.start()]), f"(?:{re.escape(m.group())}|{re.escape(version)})"]
                pos = m.end()
            parts.append(re.escape(x[pos:]))
            if not re.fullmatch("".join(parts), y):
                return False
    return True


def merge_tree(a: str, b: str) -> tuple[str, list[str]]:
    """(tree, conflicted files) of a merge of commits a and b (git merge-tree --write-tree); ('', []) on an error. A
    conflicted file holds git's conflict markers in that tree."""
    r = subprocess.run(["git", "-C", ROOT, "merge-tree", "--write-tree", "--name-only", "--no-messages", a, b],
                       capture_output=True, text=True)
    out = r.stdout.splitlines()
    if r.returncode not in (0, 1) or not out or not re.fullmatch(r"[0-9a-f]{40,64}", out[0].strip()):
        return "", []
    return out[0].strip(), ([ln for ln in out[1:] if ln.strip()] if r.returncode == 1 else [])


def beyond_merge(tree: str, sha: str, version: str, keep_docs: bool = False, enough=None) -> list[str]:
    """The files in which commit sha differs from tree by more than documents, the version lines, version stamps set to
    ``version`` and the files the precheck checks itself ([] = only those). ``keep_docs``: documents are listed too
    (the lane plan picks their checks). ``enough(bad)`` (task 0909): stop looking when it is true – the caller knows its
    answer."""
    bad = []
    for f in changed_files(tree, sha):
        if enough and bad and enough(bad):
            break
        if (is_doc_path(f) and not keep_docs) or f in PRECHECKED:
            continue
        if f in VERSION_FILES and only_version_line(git("diff", "-U0", tree, sha, "--", f)):
            continue
        old = subprocess.run(["git", "-C", ROOT, "show", f"{tree}:{f}"], capture_output=True)
        new = subprocess.run(["git", "-C", ROOT, "show", f"{sha}:{f}"], capture_output=True)
        if old.returncode == 0 and new.returncode == 0:
            try:
                if stamps_only(old.stdout.decode("utf-8"), new.stdout.decode("utf-8"), version):
                    continue
            except UnicodeDecodeError:
                pass
        bad.append(f)
    return bad


def catchup_decision(event: str, ref: str, sha: str, message: str | None = None, api=gh_api) \
        -> tuple[dict | None, str, str]:
    """(plan, why, G) for a catch-up run (task 0383), or (None, why not, '')."""
    if event != "push" or ref == "refs/heads/main":
        return None, "main or a pull request", ""
    message = git("log", "-1", "--format=%B", sha) if message is None else message
    word = next((w for w in CATCHUP_FULL_WORDS if w in message), "")
    if word:
        return None, f"'{word}' in the commit message", ""
    main = lane_base(sha)
    if not main or main == sha:
        return None, "no commit of main to compare with", ""
    import shared_lists
    version = version_at(sha)
    notes, asked = [], 0
    for c in git("rev-list", "--topo-order", f"--max-count={CANDIDATES}", sha, f"^{main}").split():
        if c == sha:
            continue
        base = git("merge-base", c, main)
        tree, conflicts = merge_tree(c, main) if base else ("", [])
        code = [f for f in conflicts if not (is_doc_path(f) or f in PRECHECKED or f in shared_lists.BY_PATH)]
        if not tree or code:            # a conflict in a document (CHANGELOG, TASKS.md) is judged with the documents
            notes.append(f"{c[:7]}: " + ("history too short" if not base else f"a conflict in {', '.join(code[:3])} "
                                         "with main (settled by hand)" if code else "git merge-tree failed"))
            continue
        # task 0792: the lists every task writes again may differ from git's merge – when they hold what both sides have
        beyond = beyond_merge(tree, sha, version, enough=lambda b: sum(f not in shared_lists.BY_PATH for f in b) > 3)
        code = [f for f in beyond if f not in shared_lists.BY_PATH]
        if code:                        # task 0909: said before the lists are read (~2 s each time) – no list can mend it
            notes.append(f"{c[:7]}: this push changes {', '.join(code[:3])}{' …' if len(code) > 3 else ''} beyond "
                         "the merge of main")
            continue
        lists = shared_lists.check_commits(ROOT, shared_lists.bases(ROOT, c, main), c, main, sha)
        lost = [x for v in lists.values() for x in v]
        if lost:
            notes.append(f"{c[:7]}: " + "; ".join(lost[:3]) + (" …" if len(lost) > 3 else ""))
            continue
        bad = [f for f in beyond if f not in lists]
        if bad:
            notes.append(f"{c[:7]}: this push changes {', '.join(bad[:3])}{' …' if len(bad) > 3 else ''} beyond "
                         "the merge of main")
            continue
        if asked >= API_CHECKS:
            notes.append(f"stopped after {API_CHECKS} commits")
            break
        asked += 1
        state, why = proven_state(c, api)
        if state != "proven":
            notes.append(f"{c[:7]}: {why}")
            continue
        import ci_groups
        # what main brought, less its own version raises (version lines, other tasks' stamps): those are no code
        main_files, own = beyond_merge(base, main, version_at(main), keep_docs=True), changed_files(base, c)
        own += [t for f in {*beyond, *conflicts} & set(lists) for t in shared_lists.BY_PATH[f].tests if t not in own]
        plan = ci_groups.catchup_plan(main_files, own, ROOT)
        if plan["full"]:                    # G is given back: a catch-up that must be full (decide_plan, M6)
            return None, (f"{c[:7]} ran green, but main brought " + "; ".join(plan["why"][:3])
                          + (" …" if len(plan["why"]) > 3 else "")), c
        return plan, (f"{c[:7]} ran green ({why}); since then only a merge of main ({len(main_files)} files main "
                      f"brought since {base[:7]}) and version lines / stamps / documents: the tests of what main "
                      f"brought, the tests this branch changed, the build"), c
    return None, ("no green commit of this branch is followed only by a merge of main and the version"
                  + (f" ({'; '.join(notes[:4])})" if notes else "")), ""


# ---------------------------------------------------------------------------------------------- stale runs (task 0383)

def stale_decision(event: str, ref: str, sha: str, api=gh_api) -> str:
    """Why this run is stale ('' = it is not): a branch push whose branch on GitHub has moved on to a commit that changes
    more than the task list (that commit starts a run of its own, which supersedes this one). Main never: a run on main
    publishes its version. A push of only TASKS.md / tasks/ starts no run, so it never makes an older run stale."""
    if event != "push" or not ref.startswith("refs/heads/") or ref == "refs/heads/main":
        return ""
    branch = ref[len("refs/heads/"):]
    try:
        head = api(f"repos/{REPO}/branches/{branch}")["commit"]["sha"]
        if head == sha:
            return ""
        cmp = api(f"repos/{REPO}/compare/{sha}...{head}")
    except Exception:                      # GitHub not reachable or an odd answer: never stop a run for that
        return ""
    files = [f.get("filename", "") for f in cmp.get("files") or []]
    if cmp.get("status") == "identical" or (files and all(f == TASK_LIST_ONLY[0] or f.startswith(TASK_LIST_ONLY[1])
                                                          for f in files)):
        return ""
    return (f"{branch} is at {head[:7]} now ({cmp.get('status', '?')}, {len(files)} files changed): that push has its "
            "own run")


def cancel_own_run(run_id: str, api_post=None) -> bool:
    """Cancel this workflow run (the precheck job needs actions: write). True when GitHub took the request."""
    if not run_id or run_id == "0":
        return False
    cmd = ["gh", "api", "-X", "POST", f"repos/{REPO}/actions/runs/{run_id}/cancel"]
    r = (api_post or subprocess.run)(cmd, capture_output=True, text=True)
    return getattr(r, "returncode", 1) == 0


def decide(event: str, ref: str, sha: str, before: str, run_id: str, api=gh_api,
           sleep=time.sleep) -> tuple[str, str, str]:
    """(mode, artifacts run id, why)."""
    return decide_plan(event, ref, sha, before, run_id, api, sleep)[:3]


def _claim_branch() -> str:
    """The branch of the version claim on main ('' = free or unreadable); the tests replace it."""
    try:
        claim = current_claim()
    except Exception:
        return ""
    return (claim or {}).get("branch", "") or ""


def decide_plan(event: str, ref: str, sha: str, before: str, run_id: str, api=gh_api, sleep=time.sleep,
                message: str | None = None, claim_branch=None) -> tuple[str, str, str, dict | None]:
    """(mode, artifacts run id, why, lane / catch-up plan or None). After reuse and docs, a catch-up (task 0383) is
    tried before a lane run: a catch-up proves the tree, a lane run does not. Task 0584e (M6): the merge of the task
    holding the version claim (a session's land step, or a train) whose catch-up would have to be full because of what
    main brought runs FULL, never lane – main cannot reuse a lane run, so it would run everything again after the
    fast-forward (0584d and 0720 both paid for that)."""
    stale = stale_decision(event, ref, sha, api)
    if stale:
        return "stale", run_id, stale, None
    mode, art, why = _decide(event, ref, sha, before, run_id, api, sleep)
    if mode != "full":
        return mode, art, why, None
    plan, up_why, g = catchup_decision(event, ref, sha, message, api)
    if plan:
        return "catchup", run_id, up_why, plan
    branch = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ""
    if g and branch and branch == (_claim_branch() if claim_branch is None else claim_branch):
        return mode, art, (f"{why} – the merge of the task holding the version claim, and its catch-up would have to "
                           f"be full ({up_why}): a full run, which main can reuse (never a lane run)"), None
    plan, lane_why = lane_decision(event, ref, sha, message)
    if plan:
        return "lane", run_id, lane_why, plan
    return mode, art, f"{why} – not a catch-up: {up_why} – not a lane run: {lane_why}", None


def _decide(event: str, ref: str, sha: str, before: str, run_id: str, api=gh_api,
            sleep=time.sleep) -> tuple[str, str, str]:
    if event == "workflow_dispatch":
        return "full", run_id, "started by hand: everything"
    on_main = ref == "refs/heads/main"
    if on_main and event == "push":
        tree = git("rev-parse", f"{sha}^{{tree}}")
        run, why = find_proven_run(tree, run_id, api)
        if run:
            return "reuse", str(run["id"]), (f"this tree ({tree[:7]}) already ran green in run {run['id']} on "
                                             f"{run['head_branch']} @ {run['head_sha'][:7]}: no tests again")
    before = before if event == "push" and before and before != ZERO and git("cat-file", "-t", before) else ""
    base = before or git("merge-base", sha, "origin/main")
    if not base or base == sha:
        return "full", run_id, "no earlier commit to compare with: everything"
    gb, files, notes = docs_basis(sha, candidates(sha, before, base), api, sleep)
    if gb:
        return "docs", run_id, (f"only documentation/version lines changed since {gb[:7]} (proven green): "
                                f"{', '.join(files[:8])}{' …' if len(files) > 8 else ''}")
    extra = f" ({'; '.join(notes[:4])})" if notes else ""
    return "full", run_id, (f"code changed since every green commit of this push and the 9 before {base[:7]}: "
                            f"everything{extra}")


# ---------------------------------------------------------------------------------------------- width (task 0400)

SLOTS = 500                # GitHub Enterprise, organization Fresing-nl since 10 Dec 2026 (task 0583s / 0583a): jobs at
                           # once (Team 60, Pro 40, Free 20); the organization's other repositories share them
MERGE_RESERVE = 55         # kept free while a claim is held: one merge run of the layout (~45 jobs with precheck, build,
                           # verdict) + main's chain of single jobs (precheck, build, verdict, release ×3, pages)
IDLE_RESERVE = 30          # kept free with no claim: a main run's start, prechecks, the owner's other projects
WIP_MIN = 60               # a work-in-progress run always gets this many jobs at once (task 0752: chosen by replaying
                           # 15 Dec 17–24 UTC at 360 and 500 slots, tasks/0752/replay.py – a run's width is fixed when it
                           # starts, and at 10 one narrow start crawled 108 min; at 60 a full run takes ≤ ~19 min that
                           # evening, ≤ ~27 min at twice its runs, while a merge run's jobs wait less than at full width)
MERGING = "tasks/MERGING.md"


def current_claim(ref: str = "origin/main") -> dict | None:
    import ci_status
    return ci_status.read_claim(git("show", f"{ref}:{MERGING}"))


def on_merge_path(event: str, ref: str, mode: str, claim: dict | None) -> tuple[bool, str]:
    """(True, why) for a run that must not wait behind work in progress: main, and the catch-up or full run of the task
    holding the claim (task 0466 point 7: a claim holder whose last push must run full got 3 jobs at once and held
    everyone up for 3.5 h; a `[full run]` pushed before the claim, or a lane run, stays work in progress). A run started
    by hand counts as merge path too (the owner or a lead wants it now)."""
    if ref == "refs/heads/main":
        return True, "main"
    if event == "workflow_dispatch":
        return True, "started by hand"
    branch = ref[len("refs/heads/"):] if ref.startswith("refs/heads/") else ""
    if mode in ("catchup", "full") and claim and branch and claim.get("branch") == branch:
        kind = "catch-up" if mode == "catchup" else "full run"
        return True, f"the {kind} of task {claim['task']}, which holds the version claim"
    return False, "work in progress"


def busy_slots(own_run: str, api=gh_api, now=None) -> int:
    """The jobs of this workflow's other runs that hold or will take a runner next (task 0752: ``census_of``'s
    ``busy`` – a job a run's own max-parallel holds back is listed as ``queued`` by GitHub, but takes no runner until one
    of its run's own jobs ends, so it is not counted). GitHub not reachable: 0."""
    return job_census(own_run, api, now=now, repos=[REPO])["busy"]


# Task 0653: the ceiling GitHub really gives, measured at every precheck and never stored (owner 11 Dec 20:43: a fixed
# lower number would hide the day GitHub lifts its limit). Seen 11 Dec 16:34 UTC: 76 jobs running, 127 waiting.
# Task 0752: only a job NOTHING OF OURS holds back is evidence of that ceiling – GitHub lists a matrix job held back by
# its run's max-parallel as `queued` (created when the matrix opened, `started_at` = `created_at`, no runner). Counting
# those as "waiting for GitHub" made every narrow run's held-back jobs a ceiling and busy slots for the next run
# (15 Dec evening: ceilings of 46 – 110, branch runs 75 – 110 min while main's 145 jobs all started within seconds).
WAIT_SEEN_S = 60           # a job queued longer than this while others run: GitHub is holding it back
CEILING_FLOOR = 60         # a ceiling seen below this counts as this (GitHub short of runners for everyone, 10 Dec evening)
TICKET = "#5132294"        # the owner's ticket with GitHub about the limit
MATRIX_JOBS = ("Linux - test suite", "Linux - real app", "Windows - install")   # jobs a run's max-parallel can hold back
WAITING = ("queued", "pending")   # task 0752: not "waiting" – that is GitHub's "waiting for an approval", no runner asked


def _org_repos(api) -> tuple[list[str], str]:
    """(the organization's repositories the token can read, a note on what it cannot see). The run's GITHUB_TOKEN reads
    this repository and the organization's public ones; private repositories of the organization (and the owner's
    personal account – House Planner) stay unseen, so their jobs count as neither running nor waiting here."""
    org = REPO.split("/")[0]
    try:
        names = [r["full_name"] for r in api(f"orgs/{org}/repos?per_page=100&type=all") if r.get("full_name")]
    except Exception:
        return [REPO], f"only {REPO} (could not list {org}'s repositories)"
    if REPO not in names:
        names.insert(0, REPO)
    return names, f"{len(names)} repositories of {org} (private ones the token cannot read are not counted)"


def open_runs(api=gh_api, repos: list[str] | None = None) -> tuple[list[dict], str]:
    """Task 0752: the open runs of the organization's repositories (``repos``: the ones the token reads) with their jobs:
    ``[{"repo", "id", "branch", "event", "jobs"}]``, and the note of ``_org_repos``. A list or job page GitHub does not
    answer (a 502, no network) leaves that run or repository out; a run with no jobs (a ghost "queued" for days) adds
    nothing."""
    seen_note = ""
    if repos is None:
        repos, seen_note = _org_repos(api)

    def runs_with(repo: str, status: str) -> list:
        return api(f"repos/{repo}/actions/runs?status={status}&per_page=100")["workflow_runs"] or []

    pool = futures.ThreadPoolExecutor(AT_ONCE)               # task 0909: side by side, until the count's budget is used up
    try:
        lists = [(repo, pool.submit(runs_with, repo, status)) for repo in repos for status in ("in_progress", "queued")]
        found, seen = [], set()
        for repo, f in lists:
            for r in _in_time(f, api) or []:
                rid = str(r.get("id"))
                if (repo, rid) not in seen:
                    seen.add((repo, rid))
                    found.append((repo, rid, r, pool.submit(run_jobs, api, rid, True, repo)))
        out = []
        for repo, rid, r, f in found:
            jobs = _in_time(f, api)
            if jobs is None:
                continue
            out.append({"repo": repo, "id": rid, "branch": r.get("head_branch") or "", "event": r.get("event") or "",
                        "jobs": jobs})
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    if _left(api) <= 0:
        seen_note += (f"{'; ' if seen_note else ''}counting stopped after its {COUNT_LIMIT} s: {len(out)} of {len(found)} "
                      "open runs read, sized with those")
    return out, seen_note


def _in_time(f, api):
    """A question's answer, or None when it failed or the budget ran out before it came."""
    left = _left(api)
    try:
        return f.result(timeout=None if left == float("inf") else max(0.0, left))
    except Exception:                                 # futures.TimeoutError too
        return None


def never_held(run: dict, claim: dict | None = None) -> bool:
    """Task 0752: a run none of whose jobs our width rule holds back – another repository's, one on main, one started by
    hand, and the push run of the branch holding the version claim (all at full width, ``on_merge_path``; a pull
    request of that branch is work in progress)."""
    if run.get("repo", REPO) != REPO or run.get("event") == "workflow_dispatch" or run.get("branch") == "main":
        return True
    return bool(claim and claim.get("branch") and run.get("branch") == claim["branch"]
                and run.get("event") != "pull_request")


def census_of(runs: list[dict], own_run: str, now, claim: dict | None = None, seen: str = "") -> dict:
    """Task 0653 / 0752: the organization's jobs at this moment, from ``open_runs``' list.

    ``running``  every job on a runner (this run's precheck too);
    ``waiting``  jobs queued that GitHub has not given a runner yet – every queued job nothing of ours holds back, and a
                 work-in-progress run's queued matrix job for its first WAIT_SEEN_S (a full-width run's jobs start in
                 seconds);
    ``waiting_long`` of those, the ones nothing of ours holds back queued over WAIT_SEEN_S – the evidence of a ceiling;
    ``held``     a work-in-progress run's matrix jobs queued over WAIT_SEEN_S: held back by that run's own max-parallel
                 (while a ceiling is seen, some of them may be waiting for GitHub too – GitHub does not say which);
    ``busy``     running + waiting outside this run: what takes a runner before a new run's jobs (``share``). A held job
                 takes a runner only when one of its own run's jobs ends: not busy;
    ``ceiling``  ``running`` when ``waiting_long`` > 0, else None (GitHub gives what we ask)."""
    from datetime import datetime
    out = {"running": 0, "waiting": 0, "waiting_long": 0, "held": 0, "busy": 0, "ceiling": None, "seen": seen}
    for r in runs:
        own = r.get("repo", REPO) == REPO and str(r.get("id")) == str(own_run)
        free = never_held(r, claim)
        for j in r.get("jobs") or []:
            st = j.get("status")
            if st == "in_progress":
                out["running"] += 1
                out["busy"] += not own
                continue
            if st not in WAITING:
                continue
            c = j.get("created_at") or j.get("started_at")
            try:
                waited = (now - datetime.fromisoformat(c.replace("Z", "+00:00"))).total_seconds()
            except Exception:
                waited = 0
            if waited > WAIT_SEEN_S and not free and str(j.get("name") or "").startswith(MATRIX_JOBS):
                out["held"] += 1
                continue
            out["waiting"] += 1
            out["waiting_long"] += waited > WAIT_SEEN_S
            out["busy"] += not own
    if out["waiting_long"] and out["running"]:
        out["ceiling"] = out["running"]
    return out


def job_census(own_run: str, api=gh_api, now=None, repos: list[str] | None = None, claim: dict | None = None) -> dict:
    """Task 0653 / 0752: ``census_of`` the organization's open runs now. GitHub not reachable: all 0, no ceiling."""
    from datetime import datetime, timezone
    now = now or datetime.now(timezone.utc)
    runs, seen = open_runs(api, repos)
    return census_of(runs, own_run, now, claim, seen)


def slots_seen(ceiling: int | None) -> int:
    """The slots a run is sized against: SLOTS, or the ceiling seen (at least CEILING_FLOOR, never above SLOTS)."""
    return SLOTS if not ceiling else min(SLOTS, max(CEILING_FLOOR, ceiling))


def width_line(census: dict, width: int, n_jobs: int) -> str:
    """Task 0653 / 0752: the run summary's line on what GitHub gives (also a notice when a ceiling is seen) – the jobs on
    a runner, waiting for GitHub and held back by our own runs' max-parallel, each apart."""
    this = f"This run: {width if width else n_jobs} jobs at once."
    held = census.get("held", 0)
    now = (f"{census.get('running', 0)} on a runner · {census.get('waiting', 0)} waiting for GitHub · {held} held back "
           f"by us")
    c = census.get("ceiling")
    if not c:
        return f"GitHub gives what we ask: {now}. {this}"
    floor = (f" (counted as {CEILING_FLOOR}: below that GitHub is likely short of runners for everyone)"
             if c < CEILING_FLOOR else "")
    return (f"GitHub ran {c} jobs at once while {census['waiting_long']} that nothing of ours holds back waited over "
            f"1 min – Enterprise should give {SLOTS} (ticket {TICKET}){floor}. Now: {now}"
            + (" (or waiting for GitHub)" if held else "") + f". {this}")


def share(merge: bool, claim: dict | None, busy: int, n_jobs: int, slots: int = SLOTS) -> int:
    """Jobs at once for one run (0 = no limit). The merge path: all, always (task 0653: it keeps asking GitHub for every
    job – our standing test of the limit). Work in progress: all when ``n_jobs`` fit in the slots free beyond the
    reserve, else what is free, at least WIP_MIN (task 0583a: counted, not divided by runs). ``slots``: SLOTS, or the
    ceiling GitHub was seen to give at this moment (``slots_seen``)."""
    if merge:
        return 0
    free = slots - (MERGE_RESERVE if claim else IDLE_RESERVE) - busy
    width = max(WIP_MIN, free)
    return 0 if n_jobs <= width else width


def own_wait(run_id: str, api=gh_api, env=os.environ) -> float:
    """Task 0956: how long this run's precheck waited for a machine, in seconds (its first step's time, JOB_T0, less the
    start of this attempt of the run); 0.0 when it cannot be read. The one sign of a short GitHub that every run has –
    the merge path does not count the jobs, and at the worst hour of 29 Dec 2026 the count got no answer at all."""
    from datetime import datetime
    try:
        t0 = float(env.get("JOB_T0") or 0)
        run = api(f"repos/{REPO}/actions/runs/{run_id}")
        began = datetime.fromisoformat((run.get("run_started_at") or run["created_at"]).replace("Z", "+00:00"))
        return max(0.0, t0 - began.timestamp()) if t0 else 0.0
    except Exception:
        return 0.0


def windows_after_build(waited: float, census: dict, width: int, slots: int = SLOTS) -> str:
    """Task 0956: '' = the Windows pieces start with the build and prepare meanwhile (task 0583a: a quiet run is ~1.5 min
    shorter); else why they are asked for only after the build: GitHub is short of machines, the build would wait for one
    itself and 16 Windows machines would stand idle until it has it. Checked on 25 runs of 28 – 29 Dec: right for every
    build that waited over 2 minutes but one of the train's (own wait 13 s, its build 2.7 min)."""
    if waited > WAIT_SEEN_S:
        return f"this precheck itself waited {waited / 60:.0f} min for a machine"
    if census.get("ceiling"):
        return f"{census['waiting_long']} jobs have waited over a minute for a machine"
    if census.get("waiting") and census["busy"] + width > slots:
        return f"{census['waiting']} jobs wait for a machine and this run does not fit beside them"
    return ""


def beside_two(n_jobs: int) -> tuple[int, int]:
    """(jobs at once, jobs held back) of a full run of ``n_jobs`` that starts beside two others of the same size while a
    claim is held – the busiest moment the layout is made for."""
    width = share(False, {"task": "0001"}, 2 * n_jobs, n_jobs) or n_jobs
    return width, n_jobs - width


def max_jobs() -> int:
    """Two other runs plus half of this one must fit in the unreserved slots."""
    return 2 * (SLOTS - MERGE_RESERVE) // 5


def layout_too_big(n_jobs: int) -> str:
    """'' or why a full run has too many jobs (task 0792; before it a number in a test that each new test file raised,
    148 -> 157). A held-back job starts when one of the first ends; every piece is about as long (TARGET_MIN), so as
    long as the held-back ones all fit into ONE more round, that run takes one piece (~5 min) longer and nobody else
    waits. From a second round on every few jobs more cost another ~5 min: that is too much. SLOTS 500 and MERGE_RESERVE
    55 put it at 178 jobs."""
    width, held = beside_two(n_jobs)
    if held <= width:
        return ""
    return (f"a full run has {n_jobs} jobs: beside two others {width} run at once and {held} wait, more than one more "
            f"round. Check the longest pieces and record the times of a green full run "
            f"(python3 tools/ci_status.py --run <id> --record), see tasks/0792")


def room_line(n_jobs: int) -> str:
    """Task 1004: how many jobs a full run may still grow – each branch sees it before the train finds out. 29 Dec 2026: a
    train of six tasks came to 180 jobs, two over, and stood red after an hour."""
    n = n_jobs
    while not layout_too_big(n + 1):
        n += 1
    if layout_too_big(n_jobs):
        return f"a full run has {n_jobs} jobs, too many: {layout_too_big(n_jobs)}"
    return f"a full run has {n_jobs} jobs, room for {n - n_jobs} more (at most {n})"


def split_width(width: int, counts: dict[str, int]) -> dict[str, int]:
    """max-parallel per matrix: the run's width shared over its matrices by their sizes, at least 1 each (a matrix
    with no job gets 1 – its job is skipped anyway). width 0: every job at once."""
    if width <= 0:
        return {k: max(1, v) for k, v in counts.items()}
    have = {k: v for k, v in counts.items() if v > 0}
    total = sum(have.values())
    out = {k: 1 for k in counts}
    if not have:
        return out
    if total <= width:
        out.update(have)
        return out
    left = max(width, len(have)) - len(have)       # 1 each first, the rest by size
    for k, v in sorted(have.items(), key=lambda kv: -kv[1]):
        extra = min(v - 1, round(left * (v - 1) / max(1, total - len(have))))
        out[k] = 1 + extra
    while sum(out[k] for k in have) > max(width, len(have)):     # rounding: take back from the widest
        k = max(have, key=lambda k: out[k])
        out[k] -= 1
    while sum(out[k] for k in have) < width:                     # and give what is left to the one with most waiting
        k = max(have, key=lambda k: have[k] - out[k])
        if have[k] - out[k] <= 0:
            break
        out[k] += 1
    return out


def untimed(event: str, ref: str, sha: str, mode: str, message: str | None = None, new=None, root: str = ROOT) -> tuple[list, list]:
    """(problems, warnings): test files and real-app tests with no recorded time that state none (task 1022). The planner
    takes 30 s for such a file; one of 197 s among them ran its piece out of time. A fault in a branch's ``[full run]``
    for the files the branch brings; a warning for everybody else's, and on a train and ``main`` (nobody waits there for it)."""
    import ci_groups
    import ci_layout
    import ci_real_app
    if mode != "full":
        return [], []
    names = ci_groups.without_time(ci_groups.load_times(root=root), root)
    have = ci_layout.load().get("real_app", {})
    names += ["tools/" + t[1] for k, t in ci_real_app.TESTS.items() if k not in have and k not in ci_real_app.PCC_TESTS]
    if not names:
        return [], []
    branch = event == "push" and ref.startswith("refs/heads/") and ref != "refs/heads/main" and not ref.startswith("refs/heads/train/")
    message = git("log", "-1", "--format=%B", sha) if message is None else message
    if new is None:
        # what main has is not the branch's: asked of main's newest commit alone (a short clone knows no common past; the
        # first way blamed a branch for five files other tasks had landed). No main at all = nobody is blamed.
        there = set(git("ls-tree", "-r", "--name-only", "origin/main", "--", "tests", "tools").split()) if branch else set()
        new = [n for n in names if n not in there] if there else []
    mine = [n for n in names if n in new] if branch and "[full run]" in message else []
    rest = [n for n in names if n not in mine]
    return ([f"no time known for {', '.join(mine)}: run `python3 tools/ci_status.py --time {' '.join(mine)}` – it runs them here, "
             "writes the seconds at the top of each, and says what to cut (task 1022: without one the planner guesses, and a piece "
             "runs out of time)"] if mine else [],
            [f"no time recorded or stated for {', '.join(rest[:12])}{' …' if len(rest) > 12 else ''}: planned at "
             f"{ci_groups.NEW_FILE_SECS:.0f} s each (`python3 tools/ci_status.py --time <file>`)"] if rest else [])


def full_run_warnings(event: str, ref: str, sha: str, message: str | None = None, api=gh_api) -> list[str]:
    """Task 0400: warnings for a "[full run]" that re-tests what already ran green (a catch-up would do), and for a
    branch's second or later "[full run]"."""
    if event != "push" or not ref.startswith("refs/heads/") or ref == "refs/heads/main":
        return []
    message = git("log", "-1", "--format=%B", sha) if message is None else message
    if "[full run]" not in message:
        return []
    out = []
    mb = lane_base(sha)
    if mb and mb != sha:
        earlier = [c for c in git("rev-list", sha, f"^{mb}").split()
                   if c != sha and "[full run]" in git("log", "-1", "--format=%B", c)]
        if earlier:
            out.append(f"this is [full run] number {len(earlier) + 1} on this branch (earlier: "
                       f"{', '.join(c[:7] for c in earlier[:3])}): CLAUDE.md – build with lane runs, ONE [full run] at "
                       "the end, a second only after a red one")
    plan, why, g = catchup_decision(event, ref, sha, message.replace("[full run]", ""), api)
    if plan:
        out.append(f"nothing of this branch's own changed since {g[:7]}'s green full run (only main's merge, version "
                   "lines, stamps, documents): without [full run] this push is a catch-up run – fewer jobs, the same proof")
    return out


# ---------------------------------------------------------------------------------------------- main

def list_releases(api=gh_api) -> list[dict]:
    return api(f"repos/{REPO}/releases?per_page=100")


def released_versions(api=gh_api, rels: list[dict] | None = None) -> set[str]:
    rels = list_releases(api) if rels is None else rels
    return {r["tag_name"][1:] for r in rels if r["tag_name"].startswith("v") and "rehearsal" not in r["tag_name"]}


def check_release_kinds(rels: list[dict]) -> list[str]:
    """Task 0356: every release whose tag does not start with 'v' (an assets pack, the site kit, the stress model …)
    must be a pre-release – GitHub never makes a pre-release "latest", and "latest" is what every installed app asks
    for its update (core/updates.py)."""
    return [f"the release {r.get('tag_name')!r} is not a pre-release: every release whose tag does not start with 'v' "
            "must be one, or it can become the apps' \"latest\" update (GitHub → Releases → edit → tick "
            "\"Set as a pre-release\")"
            for r in rels if not str(r.get("tag_name", "")).startswith("v") and not r.get("prerelease")]


# Task 0356: the real assets pack's job (tests.yml "Linux - real assets pack") runs once the pin exists (task 0358).
ASSETS_PIN = "installer/assets_pin.json"


def check_pin(rels: list[dict] | None, root: str = ROOT, api=None) -> list[str]:
    """Task 0358: the pin (installer/assets_pin.json, when there is one) reads as ``tools/assets_check.py --pin`` reads
    it and names a pack release that exists and is a pre-release – never one that can be the apps' "latest" update.
    ``rels`` None: the releases could not be listed (only the file is checked)."""
    path = os.path.join(root, ASSETS_PIN)
    if not os.path.isfile(path):
        return []
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import assets_check
    pin, problems = assets_check.read_pin(path)
    if problems or rels is None:
        return [f"{ASSETS_PIN}: {p}" for p in problems]
    rel = next((r for r in rels if r.get("tag_name") == pin["tag"]), None)
    if rel is None:                              # older than the newest 100 releases: ask for it by its tag
        try:
            rel = (api or gh_api)(f"repos/{REPO}/releases/tags/{pin['tag']}")
        except NoAnswer:                         # task 0909: GitHub is slow – as when the releases cannot be listed
            return []
        except RuntimeError:
            rel = None
    if not isinstance(rel, dict) or rel.get("tag_name") != pin["tag"]:
        return [f"{ASSETS_PIN} names the release {pin['tag']}, which is not on GitHub: upload the pack first "
                "(docs/ASSETS-RELEASE.md), then pin it"]
    if not rel.get("prerelease") or rel.get("draft"):
        return [f"{ASSETS_PIN} names {pin['tag']}, which is not a published pre-release: a pack's release must be a "
                "pre-release, so it can never become the apps' \"latest\" update"]
    return []


def real_pack_wanted(mode: str, plan: dict | None, root: str = ROOT) -> bool:
    """Every full run once the pin exists; a lane run when the pack code changed (the pin itself gives a full run)."""
    if not os.path.isfile(os.path.join(root, ASSETS_PIN)):
        return False
    return mode == "full" or (mode in ("lane", "catchup") and bool(plan and plan.get("realpack")))


def full_plan() -> dict:
    import ci_layout
    return ci_layout.plan()


def _timed_part(name: str, args: tuple) -> tuple:
    t0 = time.monotonic()
    got = globals()[name](*args)
    return got, time.monotonic() - t0


class SideBySide:
    """Task 0909: the checks that only read the checkout, each in a process of its own (they are pure calculation:
    ~40 s one after the other, ~15 s side by side on four cores). ``result(name)`` gives what the function gives, or
    raises what it raised. Without ``fork`` (Windows) or with one core they run one after the other, when asked."""

    def __init__(self, parts: dict, clock: Clock, wide: bool):
        self.parts, self.clock, self.jobs, self.pool = parts, clock, {}, None
        if wide and "fork" in multiprocessing.get_all_start_methods() and (os.cpu_count() or 1) > 1:
            self.pool = futures.ProcessPoolExecutor(min(len(parts), os.cpu_count() or 1),
                                                    mp_context=multiprocessing.get_context("fork"))
            sys.stdout.flush()
            try:
                for n, a in parts.items():
                    self.jobs[n] = self.pool.submit(_timed_part, n, a)
            except (OSError, RuntimeError):                     # no process could be started: here, one after the other
                pass

    def result(self, name: str):
        if name in self.jobs:
            try:
                got, secs = self.jobs[name].result()
            except futures.process.BrokenProcessPool:           # a process that died: do it here
                got, secs = _timed_part(name, self.parts[name])
        else:
            got, secs = _timed_part(name, self.parts[name])
        self.clock.add(name, secs)
        return got

    def close(self) -> None:
        if self.pool:
            self.pool.shutdown(wait=False, cancel_futures=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--github", action="store_true", help="in the workflow: decide the mode, write $GITHUB_OUTPUT")
    ap.add_argument("--event", default=os.environ.get("GITHUB_EVENT_NAME", "push"))
    ap.add_argument("--ref", default=os.environ.get("GITHUB_REF", ""))
    ap.add_argument("--sha", default=os.environ.get("GITHUB_SHA", ""))
    ap.add_argument("--before", default="")
    ap.add_argument("--run", default=os.environ.get("GITHUB_RUN_ID", "0"))
    args = ap.parse_args(argv)
    sha = args.sha or git("rev-parse", "HEAD")
    ref = args.ref or ("refs/heads/" + git("rev-parse", "--abbrev-ref", "HEAD"))
    on_main = ref == "refs/heads/main"

    clock = Clock()
    problems, notes = [], []
    version = init_version(read(INIT))
    main_v = version_at("origin/main")
    base = git("merge-base", sha, "origin/main") if not on_main else sha
    base_v = version_at(base) if base else main_v
    raised = on_main or version != base_v
    # The order of the list is the order on the runner's four cores: the longest first. Forked before any thread starts.
    parts = SideBySide({"check_functions": (), "check_next": (raised,), "check_groups": (), "full_plan": (),
                        "check_counts": (f"{sha}^" if on_main else base,)}, clock, wide=args.github)
    try:
        gh = Asker(CALL_LIMIT)
        rels, released = None, set()
        with clock.part("releases"):
            try:
                rels = list_releases(gh)
            except (RuntimeError, ValueError) as exc:
                notes.append(f"could not list the releases ({exc}); version compared with main only")
            if rels is not None:
                released = released_versions(rels=rels)
                problems += check_release_kinds(rels)
            try:
                problems += check_pin(rels, api=gh.part(CALL_LIMIT))
            except ValueError as exc:
                problems.append(f"{ASSETS_PIN}: GitHub's answer about the pinned pack could not be read ({exc}) – run the "
                                "precheck again")
        p, n = check_versions(version, manifest_version(read(MANIFEST)),
                              changelog_versions(read("CHANGELOG.md")), on_main=on_main, main_v=main_v,
                              base_v=base_v, released=released)
        problems += p
        notes += n
        problems += parts.result("check_counts")
        problems += parts.result("check_groups")
        problems += parts.result("check_functions")
        with clock.part("compat, tour versions, task list"):
            problems += check_compat()
            p, n = check_tour_versions(version, raised=raised)
            problems += p
            notes += n
            problems += check_tasks(read("TASKS.md"))
            notes += claude_note(len(read("CLAUDE.md").encode("utf-8")))
        p, n = parts.result("check_next")
        problems += p
        notes += n

        import ci_groups
        import ci_layout
        full_p = parts.result("full_plan") if not problems else {"pytest": [], "realapp": [], "demo": [], "windows": [],
                                                                 "jobs": []}
    finally:
        parts.close()
    pytest_m, real_m, demo_m = full_p["pytest"], full_p["realapp"], full_p["demo"]
    win_m, build, jobs_m = full_p["windows"], True, full_p["jobs"]
    mode, art_run, why, plan = ("failed" if problems else "full"), args.run, "checks only", None
    if args.github and not problems:
        with clock.part("mode"):
            try:
                mode, art_run, why, plan = decide_plan(args.event, ref, sha, args.before, args.run,
                                                       api=gh.part(DECIDE_LIMIT))
            except Exception as exc:                  # task 0466 review: GitHub's answers failing never fail a run
                mode, art_run, why, plan = "full", args.run, f"could not ask GitHub ({str(exc)[:160]}): everything", None
    if plan:
        pytest_m, real_m, demo_m, win_m, build = plan["pytest"], plan["realapp"], plan["demo"], plan["windows"], plan["build"]
        jobs_m = plan.get("jobs", [])
    if args.github and not problems:
        p, late_times = untimed(args.event, ref, sha, mode)
        problems += p
        mode = "failed" if p else mode
    else:
        late_times = []
    if mode not in ("full", "lane", "catchup"):
        jobs_m = []
    late = ""                                         # task 0956: why the Windows pieces start after the build
    if mode == "stale":
        pytest_m, real_m, demo_m, win_m, build = [], [], [], [], False
        cancelled = cancel_own_run(args.run)
        why += (" – this run is cancelled" if cancelled else " – could not cancel this run: every test job is skipped")

    realpack = real_pack_wanted(mode, plan)

    # task 0400: the merge path first – width of this run, and the warnings
    claim, par, merge_why, warns, notices, jobs_line = None, {}, "", late_times, [], ""
    n_jobs = len(pytest_m) + len(demo_m) + len(real_m) + len(win_m) + (1 if build else 0)
    if args.github and not problems:
        try:
            claim = current_claim()
        except Exception as exc:                      # never fail a run over the claim file
            notes.append(f"could not read the version claim ({exc})")
        merge, merge_why = on_merge_path(args.event, ref, mode, claim)
        census = {"running": 0, "waiting": 0, "waiting_long": 0, "held": 0, "busy": 0, "ceiling": None, "seen": ""}
        count = not merge and mode in ("full", "lane", "catchup")     # task 0909: only a run whose width depends on it
        if count:
            with clock.part("jobs at once"):
                try:                                  # task 0653: measured at every such run, never stored
                    census = job_census(args.run, gh.part(COUNT_LIMIT), claim=claim)
                except Exception as exc:
                    notes.append(f"could not count GitHub's jobs ({str(exc)[:120]})")
        busy, slots = census["busy"], slots_seen(census["ceiling"])
        width = share(merge, claim, busy, n_jobs, slots)
        if mode in ("full", "lane", "catchup"):
            par = split_width(width, {"pytest": len(pytest_m), "demo": len(demo_m), "realapp": len(real_m),
                                      "windows": len(win_m)})
            merge_why += (f": {width} jobs at once ({busy} slots busy in other runs, {slots} in all)" if width else
                          f": all {n_jobs} jobs at once" + ("" if merge else f" ({busy} slots busy in other runs)"))
        if win_m and mode in ("full", "lane", "catchup"):
            late = windows_after_build(own_wait(args.run, gh.part(AFTER_LIMIT)), census, width or n_jobs)
        if count:
            jobs_line = width_line(census, width, n_jobs)
        elif mode in ("full", "lane", "catchup"):
            jobs_line = f"not counted – the merge path takes every job. This run: {n_jobs} jobs at once."
        if census["seen"]:
            jobs_line += f" Counted: {census['seen']}."
        if census["ceiling"]:
            notices.append(jobs_line)
        if mode == "catchup" and not merge:
            warns.append("a catch-up of a branch that does not hold the version claim: take it first "
                         "(`python3 tools/ci_status.py --claim`), then merge main – this run waits like work in progress")
        after = gh.part(AFTER_LIMIT)
        with clock.part("warnings"):
            try:
                warns += full_run_warnings(args.event, ref, sha, api=after)
            except Exception as exc:
                notes.append(f"could not check for a second [full run] ({exc})")
            try:
                import ci_status
                from datetime import datetime, timezone
                q = ci_status.claim_quiet(claim, datetime.now(timezone.utc), after)
                if q:
                    warns.append(q)
            except Exception as exc:
                notes.append(f"could not check the claim's branch ({exc})")
    par = par or {"pytest": max(1, len(pytest_m)), "demo": max(1, len(demo_m)), "realapp": max(1, len(real_m)),
                  "windows": max(1, len(win_m))}

    out = ["### Precheck: " + ("FAILED" if problems else "passed"), ""]
    out += [f"- ❌ {p}" for p in problems] + [f"- ⚠️ {w}" for w in warns] + [f"- {n}" for n in notes]
    if not problems:
        out += [f"- **Mode: {mode}** – {why}"]
        if merge_why:
            out += [f"- **Width:** {merge_why} (task 0400: the merge path first)"]
        if late:
            out += [f"- **Windows after the build:** {late} (task 0956)"]
        if jobs_line:
            out += [f"- **Jobs at once:** {jobs_line}"]
        out += [f"- {note}" for note in full_p.get("notes", [])]
        if full_p["jobs"]:
            out += [f"- **Room for new tests:** {room_line(ci_layout.summary(full_p)['jobs'])} (task 1004), "
                    f"pieces of {full_p['target']:.1f} min, longer by themselves when more come (task 1038a)"]
        out += [f"- **Time:** {clock.summary(gh.calls)}"]
        out += [""]
        if mode == "full":
            s_ = ci_layout.summary(full_p)
            out += [f"- {s_['jobs']} jobs, planned ~{s_['wall']} min (longest: {s_['longest']}); tools/ci_layout.py"]
            out += [f"- job {j['name']}: ~{j['minutes']:.1f} min" for j in sorted(jobs_m, key=lambda j: -j["minutes"])]
        if mode in ("full", "lane", "catchup"):
            out += ["- real assets pack: " + ("the pinned pack is checked" if realpack else
                    "no pin yet (installer/assets_pin.json) – skipped" if not os.path.isfile(os.path.join(ROOT, ASSETS_PIN))
                    else "the pack code did not change – skipped")]
        if mode == "lane":
            out += ["- **lane run – not a release check**: the full run comes with the version raise "
                    "(or put [full run] in the commit message)"]
            out += [f"- {line}" for line in ci_groups.describe(plan)]
        if mode == "catchup":
            out += ["- **catch-up run**: the branch's full run went green; this run checks what main brought (it proves "
                    "the tree – a fast-forward of main to it is a reuse)"]
            out += [f"- {line}" for line in ci_groups.describe(plan)]
    text = "\n".join(out) + "\n"
    print(text)
    print(f"MODE: {mode} {art_run if mode == 'reuse' else ''}".rstrip())     # read by tools/ci_status.py
    if jobs_m:                                       # task 0583a: read by tools/ci_status.py (the SLOW flag)
        print("PLAN_MINUTES " + json.dumps(ci_layout.plan_minutes({"jobs": jobs_m}), sort_keys=True))
    for p in problems:
        print(f"::error title=Precheck::{p}")
    for w in warns:
        print(f"::warning title=Precheck::{w}")
    for n_ in notices:
        print(f"::notice title=Jobs at once::{n_}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(text)
    if args.github and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"mode={mode}\nartifacts_run={art_run}\n")
            fh.write(f"pytest={json.dumps(pytest_m)}\nrealapp={json.dumps(real_m)}\ndemo={json.dumps(demo_m)}\n")
            fh.write(f"windows={json.dumps(win_m)}\nbuild={'true' if build else 'false'}\n")
            fh.write(f"realpack={'true' if realpack else 'false'}\n")
            fh.write(f"winlate={'true' if late else 'false'}\n")
            fh.write(f"par={json.dumps(par)}\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
