"""Task 0909, the independent tester's file (written by an agent that did not write the code): the quicker precheck must
decide exactly what the slow one decided, whatever GitHub answers, and the count of the slots may never hold a run up.

``OLD_PRECHECK`` / ``OLD_GROUPS`` are the functions as they were before the task, copied word for word (main at
177cdd987): both versions run here against one made-up GitHub and one small made-up repository. When a RULE of the
precheck is changed on purpose, change the copy here with it (or take its test out)."""

import importlib.util
import json
import os
import random
import re
import stat
import subprocess
import sys
import threading
import time
import types
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import lru_cache

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)
import ci_groups as G  # noqa: E402
import ci_layout  # noqa: E402
import ci_precheck as P  # noqa: E402
import shared_lists  # noqa: E402

OLD_PRECHECK = r'''
def gh_api(path: str):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"gh api {path}: {r.stderr.strip() or r.stdout.strip()}")
    return json.loads(r.stdout)


def run_jobs(api, run_id, latest: bool = False, repo: str | None = None) -> list:
    """Every job of a run, page by page (task 0583d: a full run has more than 100 jobs – the first page alone missed
    the verdict and the build). 50 a page: GitHub answered 100 a page of a ~125-job run with "502 Server Error"
    every time (10 Dec 2026); a page that fails is asked twice more."""
    out, page = [], 1
    while True:
        q = f"per_page={JOBS_PAGE}&page={page}" + ("&filter=latest" if latest else "")
        for tries in range(3):
            try:
                data = api(f"repos/{repo or REPO}/actions/runs/{run_id}/jobs?{q}")
                break
            except RuntimeError:
                if tries == 2:
                    raise
                time.sleep(3 * (tries + 1))
        got = data.get("jobs") or []
        out += got
        total = data.get("total_count")
        if len(got) < JOBS_PAGE or (total is not None and len(out) >= total) or page >= 40:
            return out
        page += 1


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


def beyond_merge(tree: str, sha: str, version: str, keep_docs: bool = False) -> list[str]:
    """The files in which commit sha differs from tree by more than documents, the version lines, version stamps set to
    ``version`` and the files the precheck checks itself ([] = only those). ``keep_docs``: documents are listed too
    (the lane plan picks their checks)."""
    bad = []
    for f in changed_files(tree, sha):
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
        beyond = beyond_merge(tree, sha, version)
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


def open_runs(api=gh_api, repos: list[str] | None = None) -> tuple[list[dict], str]:
    """Task 0752: the open runs of the organization's repositories (``repos``: the ones the token reads) with their jobs:
    ``[{"repo", "id", "branch", "event", "jobs"}]``, and the note of ``_org_repos``. A list or job page GitHub does not
    answer (a 502, no network) leaves that run or repository out; a run with no jobs (a ghost "queued" for days) adds
    nothing."""
    seen_note = ""
    if repos is None:
        repos, seen_note = _org_repos(api)
    out = []
    for repo in repos:
        seen = set()
        for status in ("in_progress", "queued"):
            try:
                runs = api(f"repos/{repo}/actions/runs?status={status}&per_page=100")["workflow_runs"]
            except Exception:
                continue
            for r in runs or []:
                rid = str(r.get("id"))
                if rid in seen:
                    continue
                seen.add(rid)
                try:
                    jobs = run_jobs(api, rid, latest=True, repo=repo)
                except Exception:
                    continue
                out.append({"repo": repo, "id": rid, "branch": r.get("head_branch") or "", "event": r.get("event") or "",
                            "jobs": jobs})
    return out, seen_note

'''

OLD_GROUPS = r'''
def _names(text: str, keys: set[str]) -> bool:
    """The text mentions one of the keys as a name of its own (task 0400: ``matrix_world`` no longer names world.py)."""
    return any(re.search(rf"(?<![A-Za-z0-9_]){re.escape(k)}(?![A-Za-z0-9_])", text) for k in keys)


def _strict(text: str, keys: set[str]) -> bool:
    """The text uses one of the keys as a module (task 0400): an import of it, an attribute of it (``measure.x``),
    its file name (``measure.py``) or a quoted module name (``"measure"``, ``"blender.measure"`` – the real-app scripts'
    ``mod(...)``, ``importlib``)."""
    for k in keys:
        e = re.escape(k)
        if "." in k:                                   # a file name key ("measure.py")
            if re.search(rf"(?<![A-Za-z0-9_]){e}(?![A-Za-z0-9_])", text):
                return True
            continue
        if re.search(rf"(?<![A-Za-z0-9_.]){e}\.[A-Za-z_]", text) or re.search(rf"[\"'](?:[\w]+\.)*{e}[\"']", text) or \
                re.search(rf"(?m)^\s*(?:from\s+[\w.]*\b{e}\b|from\s+[\w.]+\s+import\s+[^\n#]*(?<![A-Za-z0-9_]){e}"
                          rf"(?![A-Za-z0-9_])|import\s+[^\n#]*(?<![A-Za-z0-9_]){e}(?![A-Za-z0-9_]))", text):
            return True
    return False

'''


def _twin(name: str, old: str):
    """A second copy of a module with the old functions put in place of the new ones."""
    spec = importlib.util.spec_from_file_location(f"{name}_before_0909", os.path.join(TOOLS, f"{name}.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    exec(compile(old, f"<{name} before 0909>", "exec"), m.__dict__)
    return m


P0, G0 = _twin("ci_precheck", OLD_PRECHECK), _twin("ci_groups", OLD_GROUPS)


@contextmanager
def old_groups():
    """``import ci_groups`` inside the old functions gives the old one."""
    sys.modules["ci_groups"] = G0
    try:
        yield
    finally:
        sys.modules["ci_groups"] = G


@pytest.fixture(autouse=True)
def no_long_pauses(monkeypatch):
    """The pauses between two tries cost nothing here (this module's own ``time`` stays the real one)."""
    quick = types.SimpleNamespace(sleep=lambda s: None, monotonic=time.monotonic, time=time.time,
                                  perf_counter=time.perf_counter)
    for m in (P, P0):
        monkeypatch.setattr(m, "time", quick)
    yield


def answer(fn, *a, **k):
    """What a function gives, or the kind of error it raises."""
    try:
        return "ok", fn(*a, **k)
    except Exception as exc:
        return "error", type(exc).__name__


# ---------------------------------------------------------------------------------- 1. a run's jobs, page by page

FAULTS = ("", "once", "twice", "always", "rubbish", "half", "null jobs", "no jobs key", "null total", "no total",
          "low total", "high total", "text total", "zero total", "not a dict", "null", "null job")


class Pages:
    """The job pages of one run with a fault per page; ``slow``: pages answer in any order."""

    def __init__(self, n: int, faults: dict, slow=None):
        self.n, self.faults, self.slow, self.asked, self.lock = n, faults, slow, {}, threading.Lock()

    def __call__(self, path, limit=None):
        page = int(re.search(r"[&?]page=(\d+)", path).group(1))
        with self.lock:
            nth = self.asked[page] = self.asked.get(page, 0) + 1
            nap = self.slow.random() * 0.001 if self.slow else 0
        time.sleep(nap)
        f = self.faults.get(page, "")
        if (f, nth) in (("once", 1), ("twice", 1), ("twice", 2)) or f == "always":
            raise RuntimeError("HTTP 502")
        if f == "rubbish":
            return json.loads("<html>")
        jobs = [{"name": f"job {i}"} for i in range(self.n)][(page - 1) * 50:page * 50]
        if f == "half":
            jobs = jobs[:len(jobs) // 2]
        if f == "null job":
            jobs = [None, *jobs[1:]]
        data = {"total_count": self.n, "jobs": jobs}
        if f == "null jobs":
            data["jobs"] = None
        if f == "no jobs key":
            del data["jobs"]
        if f == "no total":
            del data["total_count"]
        data.update({"null total": {"total_count": None}, "low total": {"total_count": 60},
                     "high total": {"total_count": self.n + 170}, "text total": {"total_count": str(self.n)},
                     "zero total": {"total_count": 0}}.get(f, {}))
        return {"not a dict": ["x"], "null": None}.get(f, data)


def same_jobs(n, faults, seed=0):
    old = answer(P0.run_jobs, Pages(n, faults), 5)
    slow = random.Random(seed)
    assert answer(P.run_jobs, Pages(n, faults, slow), 5) == old, (n, faults)
    asker = Pages(n, faults, slow)
    assert answer(P.run_jobs, P.Asker(60, asker), 5, latest=True) == old, (n, faults, "Asker")
    assert max(asker.asked.values()) <= 3
    return old


@pytest.mark.parametrize("n", [0, 1, 49, 50, 51, 100, 101, 180, 400, 2600])
def test_a_runs_jobs_whatever_one_page_does(n):
    assert same_jobs(n, {})[0] == "ok"
    for page in (1, 2, 3, 4, 8):
        for f in FAULTS[1:] if n <= 400 else ("always", "half", "no total"):
            same_jobs(n, {page: f})


def test_a_runs_jobs_with_faults_everywhere():
    rnd = random.Random(909)
    seen = set()
    for i in range(220):
        n = rnd.choice([0, 1, 49, 50, 51, 99, 100, 101, 150, 151, 180, 250, 400])
        faults = {p: rnd.choice(FAULTS) for p in range(1, 10) if rnd.random() < 0.4}
        seen.add(same_jobs(n, faults, i)[0])
    assert seen == {"ok", "error"}


def test_a_page_past_the_end_may_fail_or_never_come():
    """Page 2 is short: the old rules end there. What pages 3 … 8 do (asked ahead) does not matter, nor how long."""
    gone = threading.Event()

    def api(path):
        page = int(re.search(r"&page=(\d+)", path).group(1))
        if page > 2:
            if page % 2:
                raise ValueError("rubbish")
            gone.wait(20)
        return {"total_count": 400, "jobs": [{"name": page}] * (50 if page == 1 else 7)}
    t0 = time.monotonic()
    try:
        assert len(P.run_jobs(api, 5)) == 57
        assert time.monotonic() - t0 < 2
    finally:
        gone.set()


# ---------------------------------------------------------------------------------- 2. which tests name a file

BITS = ["alpha", "bet", "x", "_", ".", "-", " ", "\n", "\t", "'", '"', "#", ",", "(", "import ", "from ", "import", "from",
        "é", "ß", "٣", "²", "a", "Z", "9", "\r\n", "\u2028", "\u00a0", "py", "mod(", "*", "\\", "ı", "ſ", "K"]
KEYS = ["alpha", "alpha.py", "bet", "alpha-bet", "alpha-bet.md", "alpha.bet.gz", "_alpha", "alpha_", "-alpha", "alpha-", ".alpha",
        "alpha.", "éalpha", "alphaé", "alphaébet", "---", "...", "é9é", "٣٣٣", "a.b", "a b", "alpha\nbet", "alpha bet.py",
        "ALPHA", "+alpha+", "al\\pha", "²alpha", "[x]", "bet.alpha"]


def both(text, keys):
    for name in ("_strict", "_names"):
        old, new = getattr(G0, name)(text, keys), getattr(G, name)(text, keys)
        assert (new, type(new)) == (old, type(old)), (name, text, keys)
    return old


def test_a_name_in_any_text_is_found_as_before():
    rnd = random.Random(2909)
    hits = 0
    for i in range(12000):
        key = rnd.choice(KEYS)
        text = "".join(rnd.choice([key, *BITS]) if rnd.random() < 0.9 else key for _ in range(rnd.randint(1, 9)))
        hits += both(text, {key} if i % 3 else {key, rnd.choice(KEYS)})
    assert 1500 < hits < 11000


@pytest.mark.parametrize("key", KEYS)
def test_a_name_in_every_place_is_found_as_before(key):
    edge = ["", "x", "_", ".", "-", " ", "\n", "'", "#", "é", "٣"]
    for a in edge:
        for b in edge:
            for frame in ("{}", "import {}", "from {} import x", "from a.b import (\n  {})", "from .. import x, {}", "import\n{}",
                          "from\n a.{}\nimport x", "'{}'", '"a.{}"', "'é.{}'", "{}.x", "from a import x #{}", " \n import a, {}"):
                both(frame.format(a + key + b), {key})


@pytest.fixture
def quick_packing(monkeypatch):
    """What a plan is made of (``pick``) is tested here, not how ci_layout packs it (~0.4 s a plan, not changed)."""
    def plan(times, root, pick):
        p = {k: [{"what": list(pick[f])}] if pick[f] else [] for k, f in (("pytest", "pytest"), ("realapp", "real"),
                                                                          ("windows", "windows"))}
        return {**p, "demo": [], "jobs": [{"kind": "x", "name": json.dumps(pick), "minutes": 1.0}]}
    monkeypatch.setattr(ci_layout, "plan", plan)


def small_repo(root, n=6):
    """A made-up repository: core/alpha0.py … with tests, one module that only another module imports, documents."""
    def put(path, text):
        p = os.path.join(root, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
    put("fresing_render/__init__.py", '__version__ = "0.1.1"\n')
    put("fresing_render/blender_manifest.toml", 'version = "0.1.1"\n')
    put("CHANGELOG.md", "## 0.1.1 – x\n")
    put("TASKS.md", "x\n")
    put("docs/guide/a.md", "x\n")
    for i in range(n):
        put(f"fresing_render/core/alpha{i}.py", f"A = {i}\nB = 1\n")
        put(f"tests/test_alpha{i}.py", f"from core import (x,\n  alpha{i})\nalpha{i}.A\n")
    put("fresing_render/core/hidden_one.py", "A = 1\n")
    put("fresing_render/blender/user_of_it.py", "from ..core import hidden_one\n")
    put("fresing_render/blender/ops_user.py", "from . import user_of_it\n")
    put("fresing_render/core/nobody.py", "A = 1\n")
    put("fresing_render/core/überalles.py", "A = 1\n")
    put("fresing_render/core/ab.py", "A = 1\n")
    put("tests/test_odd.py", "import ops_user\n# überalles is named in passing, and SEARCH-WORDS.md\nab\n")
    put("tests/test_piece.py", 'SPLIT_FROM = "test_alpha1"\n')
    put("tests/data/SEARCH-WORDS.md", "x\n")
    put("tools/ci_times.json", '{"pytest_files": {}}\n')
    put("tools/helper.py", "import subprocess\n")
    return put


def same_plan(files, root, **k):
    old, new = G0.lane_plan(files, root, **k), G.lane_plan(files, root, **k)
    assert new == old, files
    return new


def test_the_plan_of_a_small_repository_is_the_same(quick_packing, tmp_path):
    root = str(tmp_path)
    small_repo(root)
    every = sorted(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/") for d, _s, fs in os.walk(root) for f in fs)
    assert not same_plan(["fresing_render/core/hidden_one.py"], root)["full"]              # two imports away from its test
    kinds = {same_plan([f], root, catchup=c)["full"] for f in every for c in (False, True)}
    assert kinds == {True, False}
    rnd = random.Random(3)
    for _ in range(12):
        mine, brought = rnd.sample(every, 4), rnd.sample(every, 3)
        assert G.catchup_plan(brought, mine, root) == G0.catchup_plan(brought, mine, root)
    texts = G0._sources(root)
    assert G._sources(root) == texts
    for f in every:
        assert G._importers(root, f, texts) == G0._importers(root, f, texts)


def test_the_plan_of_real_files_is_the_same(quick_packing):
    """Two of this repository's own files (the old way takes ~2 s a file)."""
    files = [f for f in ("fresing_render/core/geo.py", "docs/SEARCH-WORDS.md") if os.path.isfile(os.path.join(ROOT, f))]
    assert len(files) == 2
    assert G.catchup_plan(files, ["tests/test_updates.py"]) == G0.catchup_plan(files, ["tests/test_updates.py"])


# ---------------------------------------------------------------------------------- 3. the mode

def asked_once(root):
    """git's answers in the made-up repository never change: each is asked once for the whole file."""
    @lru_cache(maxsize=None)
    def git(*a):
        r = subprocess.run(["git", "-C", root, *a], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    @lru_cache(maxsize=None)
    def ran(*cmd):
        return subprocess.run(list(cmd), capture_output=True)

    def run(cmd, capture_output=True, text=False):
        r = ran(*cmd)
        return types.SimpleNamespace(returncode=r.returncode, stdout=r.stdout.decode() if text else r.stdout)
    return git, run, {n: lru_cache(maxsize=None)(getattr(shared_lists, n)) for n in ("check_commits", "bases")}


@pytest.fixture(scope="module")
def repo(tmp_path_factory):
    """main: c0 – m1 (a change in alpha0 and a new version). The branch from c0: g1 (code) – g2 (documents) – g3 (code), then
    merges of main with nothing / the version / code / the shared lists besides."""
    root = str(tmp_path_factory.mktemp("precheck0909") / "repo")
    os.makedirs(root)
    put = small_repo(root)
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    for w in ("AUTHOR", "COMMITTER"):
        env.update({f"GIT_{w}_NAME": "t", f"GIT_{w}_EMAIL": "t@example.com"})
    day = [1798200000]

    def git(*a):
        if a[0] == "commit":                                  # fixed dates: the same commit ids, so the same cases, every time
            day[0] += 60
            env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{day[0]} +0000"
        return subprocess.run(["git", "-C", root, *a], check=True, capture_output=True, text=True, env=env).stdout.strip()

    def commit(message, **files):
        for path, text in files.items():
            put(path.replace("__", "/"), text)
        return save(message)

    def save(message):
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", message)
        c[message.split()[0]] = git("rev-parse", "HEAD")

    c = {}
    core = "fresing_render/core/alpha{}.py".format
    row1 = '{"pytest_files": {"tests/test_alpha1.py": 9.0}}\n'
    rows = '{"pytest_files": {"tests/test_alpha0.py": 2.0, "tests/test_alpha1.py": 9.0}}\n'
    git("init", "-q", "-b", "main")
    save("c0")
    put(core(0), "A = 0\nB = 2\n")
    put("tools/ci_times.json", '{"pytest_files": {"tests/test_alpha0.py": 2.0}}\n')
    put("fresing_render/blender_manifest.toml", 'version = "0.1.2"\n')
    put("fresing_render/__init__.py", '__version__ = "0.1.2"\n')
    put("CHANGELOG.md", "## 0.1.2 – y\n## 0.1.1 – x\n")
    save("m1")
    put("TASKS.md", "y\n")
    save("m2")
    git("checkout", "-q", "-b", "work", c["c0"])
    put(core(1), "A = 1\nB = 3\n")
    save("g1")
    put("docs/guide/a.md", "y\n")
    save("g2")
    put("tests/test_alpha2.py", "import alpha2\n")
    put("tools/ci_times.json", row1)
    save("g3")
    put("docs/guide/a.md", "z\n")
    save("g4")
    put("docs/guide/a.md", "zz\n")
    save("g5 [full run]")
    git("checkout", "-q", "-b", "merged", c["g4"])
    subprocess.run(["git", "-C", root, "merge", "-q", "--no-commit", "--no-ff", c["m2"]], capture_output=True, env=env)
    put("tools/ci_times.json", rows)                          # both added a row: git stops, the union is the right answer
    save("clean")

    def on_top(name, base="clean", **_):
        git("checkout", "-q", "-B", name, c[base])
    on_top("ver")
    put("fresing_render/blender_manifest.toml", 'version = "0.1.3"\n')
    put("fresing_render/__init__.py", '__version__ = "0.1.3"\n')
    put("CHANGELOG.md", "## 0.1.3 – z\n## 0.1.2 – y\n## 0.1.1 – x\n")
    save("ver")
    put("docs/guide/a.md", "after\n")
    save("verdoc")
    for k in (1, 3, 4, 6):                                    # code beside the merge: 4 files is where the new way stops looking
        on_top(f"code{k}")
        for i in range(k):
            put(f"fresing_render/core/more{i}.py", "A = 1\n")
        save(f"code{k}")
    on_top("lost")                                            # the shared list lost both rows
    put("tools/ci_times.json", '{"pytest_files": {}}\n')
    save("lost")
    on_top("lostcode")
    put("tools/ci_times.json", '{"pytest_files": {}}\n')
    for i in range(5):
        put(f"fresing_render/core/more{i}.py", "A = 1\n")
    save("lostcode")
    git("update-ref", "refs/remotes/origin/main", c["m2"])
    trees = {x: git("rev-parse", f"{x}^{{tree}}") for x in c.values()}
    return types.SimpleNamespace(root=root, c=c, trees=trees, asked=asked_once(root))


def jobs_of(rnd, kind):
    n = rnd.choice([4, 20, 49, 50, 51, 100, 101, 180, 400])
    names = [f"Linux - test suite {i}" for i in range(n)]
    concl = {"green": "success", "red": "success", "docs": "skipped"}.get(kind, None)
    out = [{"name": x, "status": "completed", "conclusion": concl} for x in names]
    must = [("Precheck (x)", "success"), ("Build the Windows installer zip", None if kind == "docs" else "success"),
            ({"lane": "Tests - verdict (lane run - not a release check)"}.get(kind, "Tests - verdict"),
             "failure" if kind == "red" else "success")]
    if kind in ("docs", "going"):
        must.pop()
    if kind == "no build":
        must.pop(1)
    for name, c in must:
        out.insert(rnd.randint(0, len(out)), {"name": name, "status": "completed", "conclusion": c})
    return out


class GitHub:
    """One made-up GitHub: every answer follows from the seed, the path, how often that question failed so far, and the clock
    that the wait for a docs run moves – so both versions are told the same."""

    def __init__(self, repo, seed, faulty):
        self.clock, self.failed, self.lock, self.asked = 0.0, {}, threading.Lock(), []
        rnd = random.Random(seed)
        self.seed, self.repo = seed, repo
        self.runs, self.jobs, rid = {}, {}, 100
        for name, sha in repo.c.items():
            self.runs[sha] = []
            for _ in range(rnd.choice([0, 1, 1, 2])):
                kind = rnd.choice(["green", "green", "green", "red", "lane", "docs", "docs", "going", "no build"])
                rid += 1
                self.jobs[rid] = (kind, jobs_of(rnd, kind), rnd.choice([30, 60, 200, 900]))
                self.runs[sha].append({"id": rid, "head_sha": sha, "head_branch": "work", "created_at": f"2026-12-25T10:{rid % 60}:00Z",
                                       "head_commit": {"tree_id": repo.trees[sha]}})
        self.faulty = faulty
        self.head = rnd.choice(["same", "same", "same", "moved", "moved tasks", "gone"])

    def fault(self, path):
        if not self.faulty:
            return ""
        r = random.Random(f"{self.seed} {path.replace('&filter=latest', '')}")
        return r.choice(FAULTS[1:]) if r.random() < self.faulty else ""

    def _run(self, r):
        kind, _jobs, ends = self.jobs[r["id"]]
        going = kind == "going" or (kind == "docs" and self.clock < ends)
        return {**r, "status": "in_progress" if going else "completed",
                "conclusion": None if going else "failure" if kind == "red" else "success"}

    def _jobs(self, rid):
        kind, jobs, ends = self.jobs[rid]
        if kind == "docs" and self.clock >= ends:
            done = [{**j, "conclusion": j["conclusion"] or "success"} for j in jobs]
            return [*done, {"name": "Tests - verdict", "status": "completed", "conclusion": "success"}]
        return jobs

    def __call__(self, path, limit=None):
        key = path.replace("&filter=latest", "")
        with self.lock:
            self.asked.append(key)
        f = self.fault(path)
        if f in ("once", "twice", "always"):
            with self.lock:
                n = self.failed[key] = self.failed.get(key, 0) + 1
            if f == "always" or n <= {"once": 1, "twice": 2}[f]:
                raise RuntimeError("HTTP 502")
        if f == "rubbish":
            return json.loads("<html>")
        if f == "null":
            return None
        m = re.search(r"/runs/(\d+)/jobs\?per_page=(\d+)&page=(\d+)", path)
        if m:
            rid, per, page = map(int, m.groups())
            every = self._jobs(rid)
            data = {"total_count": len(every), "jobs": every[(page - 1) * per:page * per]}
            if f == "half":
                data["jobs"] = data["jobs"][:20]
            if f == "null jobs":
                data["jobs"] = None
            if f == "null job":
                data["jobs"] = [None]
            if f.endswith("total"):
                data["total_count"] = {"low total": 60, "high total": 900, "zero total": 0, "text total": "7"}.get(f)
            return data
        if "/artifacts" in path:
            names = P.ARTIFACTS if f != "half" else P.ARTIFACTS[:1]
            return {"artifacts": [{"name": a, "expired": False} for a in names]}
        if "/branches/" in path:
            if self.head == "gone":
                raise RuntimeError("HTTP 404")
            return {"commit": {"sha": self.sha if self.head == "same" else "f" * 40}}
        if "/compare/" in path:
            return {"status": "ahead", "files": [{"filename": "TASKS.md" if self.head == "moved tasks" else "a.py"}]}
        m = re.search(r"head_sha=(\w+)", path)
        if m:
            return {"workflow_runs": [self._run(r) for r in self.runs.get(m.group(1), [])]}
        if "status=success" in path:
            got = [self._run(r) for rs in self.runs.values() for r in rs]
            return {"workflow_runs": [r for r in got if r["conclusion"] == "success"]}
        raise AssertionError(path)


SEEDS = 6                                                     # tried once with 60 against the real old files: no difference
PUSHES = [("push", "main", "m2", "m1"), ("push", "main", "m1", "c0"), ("push", "main", "clean", "m2"), ("push", "main", "ver", "m2"),
          ("push", "work", "g1", ""), ("push", "work", "g2", "g1"), ("push", "work", "g3", "g2"), ("push", "work", "g5", "g3"),
          *[("push", "work", x, "g4") for x in ("clean", "ver", "verdoc", "code1", "code3", "code4", "code6", "lost", "lostcode")],
          ("push", "work", "verdoc", "ver"), ("pull_request", "work", "ver", ""), ("workflow_dispatch", "work", "ver", ""),
          ("push", "work", "ver", "0" * 40)]


@pytest.fixture
def in_repo(repo, monkeypatch, quick_packing):
    """Both versions work in the made-up repository; git's answers there never change, so each is asked once."""
    git, run, listed = repo.asked
    sub = types.SimpleNamespace(run=run)
    for m in (P, P0):
        monkeypatch.setattr(m, "ROOT", repo.root)
        monkeypatch.setattr(m, "git", lambda *a, check=False: git(*a))
        monkeypatch.setattr(m, "subprocess", sub)
    for name, f in listed.items():
        monkeypatch.setattr(shared_lists, name, f)
    for m in (G, G0):
        plans, make = {}, m.lane_plan

        def lane(files, root, times=None, extra=(), catchup=False, diff_of=None, plans=plans, make=make):
            key = json.dumps([sorted(files), sorted(extra), catchup, [diff_of(f) for f in sorted(files)] if diff_of else 0])
            plans[key] = plans.get(key) or make(files, root, times, extra=extra, catchup=catchup, diff_of=diff_of)
            return plans[key]
        monkeypatch.setattr(m, "lane_plan", lane)
    return repo


def decide(mod, gh, push, repo, api, claim=""):
    event, ref, sha, before = push
    gh.sha = repo.c[sha]

    def sleep(s):
        gh.clock += s
    try:
        got = mod.decide_plan(event, f"refs/heads/{ref}", repo.c[sha], repo.c.get(before, before), "9", api=api, sleep=sleep,
                              claim_branch=claim)
    except Exception:                                         # what main() makes of it
        return "full", "9", "GitHub", None
    return got[0], got[1], got[2] if got[0] != "full" else "", got[3]


def same_mode(repo, push, seed, faulty, claim=""):
    gh0, gh1 = GitHub(repo, seed, faulty), GitHub(repo, seed, faulty)
    with old_groups():
        old = decide(P0, gh0, push, repo, gh0, claim)
    asker = P.Asker(3600, gh1)
    new = decide(P, gh1, push, repo, asker, claim)
    assert new[:2] == old[:2] and new[3] == old[3], (push, seed, faulty, new[2], old[2])
    assert new[2] == old[2]
    assert len(gh1.asked) <= len(gh0.asked) + 9 * len(gh0.jobs)
    return old[0]


@pytest.mark.parametrize("faulty", [0, 0.12, 0.4])
def test_the_mode_is_the_same_whatever_github_answers(in_repo, faulty):
    seen = {}
    for seed in range(SEEDS):
        for push in PUSHES:
            m = same_mode(in_repo, push, seed, faulty, claim="work" if seed % 4 == 0 else "")
            seen[m] = seen.get(m, 0) + 1
    assert {"full", "lane", "catchup", "docs", "reuse", "stale"} <= set(seen), seen


def test_the_mode_is_the_same_when_every_page_fails(in_repo, monkeypatch):
    for f in ("always", "twice", "rubbish", "null jobs", "half"):
        monkeypatch.setattr(GitHub, "fault", lambda self, path, f=f: f if "/jobs?" in path else "")
        for push in PUSHES:
            same_mode(in_repo, push, 1, 1)


def all_green(repo, only):
    gh = GitHub(repo, 0, 0)
    gh.head = "same"
    gh.jobs = {i: ("green", jobs_of(random.Random(i), "green"), 0) for i in range(1, 9)}
    gh.runs = {sha: [] for sha in repo.c.values()}
    for i, name in enumerate(only):
        gh.runs[repo.c[name]] = [{"id": i + 1, "head_sha": repo.c[name], "head_branch": "work", "created_at": "x",
                                  "head_commit": {"tree_id": repo.trees[repo.c[name]]}}]
    return gh


@pytest.mark.parametrize("sha,mode", [("clean", "catchup"), ("ver", "catchup"), ("lost", "lane"),
                                      ("code1", "full"), ("code3", "full"), ("code4", "full"), ("code6", "full"),
                                      ("lostcode", "full")])
def test_a_catch_up_stays_one_and_code_beside_the_merge_never_becomes_one(in_repo, sha, mode):
    """G = g4 ran green. ``more0.py`` is named by no test, so code beside the merge is full there."""
    push = ("push", "work", sha, "g4")
    gh = all_green(in_repo, ["g4"])
    got = decide(P, gh, push, in_repo, P.Asker(3600, gh))
    want = mode
    with old_groups():
        gh = all_green(in_repo, ["g4"])
        assert decide(P0, gh, push, in_repo, gh)[0] == got[0]
    assert got[0] == want


def test_stopping_early_never_hides_what_is_beside_the_merge(in_repo):
    """beyond_merge with the stop used by catchup_decision: empty exactly when the full list is empty of code."""
    c = in_repo.c
    for sha in c.values():
        for g in (c["g3"], c["g4"], c["g5"]):
            tree, _ = P.merge_tree(g, c["m2"])
            if not tree:
                continue
            old = P0.beyond_merge(tree, sha, "0.1.3")
            new = P.beyond_merge(tree, sha, "0.1.3", enough=lambda b: sum(f not in shared_lists.BY_PATH for f in b) > 3)
            assert new == old[:len(new)]
            code = [f for f in old if f not in shared_lists.BY_PATH]
            assert new == old or len(code) > 3
            assert bool([f for f in new if f not in shared_lists.BY_PATH]) == bool(code)
            assert P.beyond_merge(tree, sha, "0.1.3") == old


# ---------------------------------------------------------------------------------- 4. counting the slots

def census_github(seed, faulty):
    """The organization's open runs with a fault here and there (the same for both versions)."""
    rnd = random.Random(seed)
    other = f"{P.REPO.split('/')[0]}/other"
    runs = {repo: [{"id": 100 * k + i, "head_branch": rnd.choice(["main", "a", "b", None]), "event": rnd.choice(["push", "pull_request"])}
                   for i in range(rnd.randint(0, 6))] for k, repo in enumerate((P.REPO, other), 1)}
    jobs = {r["id"]: [{"name": rnd.choice(["Linux - test suite 1", "Precheck", "x", None]),
                       "status": rnd.choice(["in_progress", "queued", "pending", "completed", "waiting"]),
                       "created_at": rnd.choice(["2026-12-25T22:00:00Z", "2026-12-25T22:09:50Z", None, "rubbish"])}
                      for _ in range(rnd.choice([0, 3, 50, 51, 130, 180]))] for rs in runs.values() for r in rs}
    failed, lock = {}, threading.Lock()

    def ask(path, limit=None):
        key = path.replace("&filter=latest", "")
        f = random.Random(f"{seed} {key}")
        f = f.choice(FAULTS[1:]) if f.random() < faulty else ""
        with lock:
            n = failed[key] = failed.get(key, 0) + 1
        time.sleep((n * 7919 + len(key)) % 5 * 0.0005)
        if f == "always" or (f, n) in (("once", 1), ("twice", 1), ("twice", 2)):
            raise RuntimeError("HTTP 502")
        if f == "rubbish":
            return json.loads("<html>")
        if f in ("null", "not a dict"):
            return None if f == "null" else ["x"]
        if path.startswith("orgs/"):
            return [{"full_name": P.REPO}, {"full_name": other}, {}]
        m = re.search(r"/runs/(\d+)/jobs\?per_page=50&page=(\d+)", path)
        if m:
            every = jobs[int(m.group(1))]
            page = every[(int(m.group(2)) - 1) * 50:int(m.group(2)) * 50]
            return {"total_count": {"null total": None, "high total": 999, "low total": 1}.get(f, len(every)),
                    "jobs": None if f == "null jobs" else page[:9] if f == "half" else page}
        rs = runs[re.match(r"repos/([^/]+/[^/]+)/", path).group(1)]
        half = len(rs) // 2
        return {"workflow_runs": None if f == "null jobs" else rs[:half + 1] if "in_progress" in path else rs[half:]}
    return ask


NOW = datetime(2026, 12, 25, 22, 10, tzinfo=timezone.utc)


def test_with_time_enough_the_count_is_the_same():
    for seed in range(18):
        for faulty in (0, 0.25):
            old = answer(P0.job_census, "101", census_github(seed, faulty), now=NOW, claim={"branch": "a", "task": "1"})
            new = answer(P.job_census, "101", P.Asker(600, census_github(seed, faulty)), now=NOW, claim={"branch": "a", "task": "1"})
            plain = answer(P.job_census, "101", census_github(seed, faulty), now=NOW, claim={"branch": "a", "task": "1"})
            assert new == old and plain == old, (seed, faulty)


def silent_github(what, runs=30):
    """GitHub answers everything but ``what`` (which takes as long as the asker lets it)."""
    def ask(path, limit):
        if re.search(what, path):
            time.sleep(limit)
            raise RuntimeError("no answer")
        if path.startswith("orgs/"):
            return [{"full_name": P.REPO}]
        m = re.search(r"/runs/(\d+)/jobs.*&page=(\d+)", path)
        if m:
            return {"total_count": 180, "jobs": [{"name": "x", "status": "in_progress"}] * (50 if int(m.group(2)) < 4 else 30)}
        return {"workflow_runs": [{"id": i} for i in range(runs)] if "in_progress" in path else []}
    return ask


@pytest.mark.parametrize("what,running", [
    (r".", 0), (r"^orgs/", 0), (r"status=in_progress", 0), (r"status=queued", 30 * 180), (r"/jobs", 0), (r"&page=1&", 0), (r"&page=4&", 0),
    (r"/runs/\d/jobs", 20 * 180), (r"/runs/7/jobs.*page=3", 29 * 180)])
def test_the_count_ends_with_its_budget_and_uses_what_it_has(what, running):
    t0 = time.monotonic()
    c = P.job_census("999", P.Asker(0.5, silent_github(what)), now=NOW)
    assert time.monotonic() - t0 < 0.5 + 1.5
    assert c["running"] == running and "counting stopped" in c["seen"]
    json.dumps(c)


def test_a_github_that_answers_errors_only_never_fails_the_count(monkeypatch):
    monkeypatch.setattr(P, "time", time)                                       # with the real pauses of 3 and 6 s
    for exc in (RuntimeError("HTTP 502"), ValueError("<html>"), KeyError("workflow_runs"), FileNotFoundError("gh")):
        def ask(path, limit, exc=exc):
            if path.startswith("orgs/") or "status=" in path and isinstance(exc, KeyError):
                raise exc
            if "status=" in path:
                return {"workflow_runs": [{"id": i} for i in range(20)]}
            raise exc
        t0 = time.monotonic()
        c = P.job_census("9", P.Asker(1.0, ask), now=NOW)
        assert time.monotonic() - t0 < 2.5 and c["running"] == 0 and c["ceiling"] is None


def test_the_count_keeps_its_budget_when_the_mode_left_questions_open():
    """A REAL FAULT of 0909's first version: pages asked ahead that the mode did not wait for (a short page 2 ended the list)
    still hold the gate of AT_ONCE questions, and Asker waits for the gate without a limit – the count's first question (the
    list of repositories, asked by the main thread) then waits far past COUNT_LIMIT."""
    free = threading.Event()

    def ask(path, limit):
        m = re.search(r"/runs/\d+/jobs.*[&?]page=(\d+)", path)
        if m and int(m.group(1)) > 2:
            free.wait(min(limit, 1.0))
            raise RuntimeError("no answer")
        if m:
            return {"total_count": 500, "jobs": [{"name": "x", "status": "in_progress"}] * (50 if m.group(1) == "1" else 9)}
        return [] if path.startswith("orgs/") else {"workflow_runs": []}
    gh = P.Asker(60, ask)
    for run in range(2):
        assert len(P.run_jobs(gh, run)) == 59
    time.sleep(0.05)
    t0 = time.monotonic()
    try:
        P.job_census("9", gh.part(0.5), now=NOW)
        took = time.monotonic() - t0
    finally:
        free.set()
    assert took < 1.6, f"a budget of 0.5 s took {took:.1f} s"


def test_pages_nobody_waits_for_are_not_asked_again():
    """A REAL FAULT of 0909's first version. A short page 2 ended the list, pages 3 … 7 were asked ahead and fail: nobody reads them, yet each is asked twice more
    (45 + 3 + 45 + 6 + 45 s when GitHub is silent). They hold the gate, and the program cannot end before they do."""
    asked, lock, left = [], threading.Lock(), threading.Event()

    def ask(path, limit):
        page = int(re.search(r"[&?]page=(\d+)", path).group(1))
        with lock:
            asked.append(page)
        if page > 2:
            left.wait(5)                                                       # no answer until the caller has gone on
            raise RuntimeError("no answer")
        return {"total_count": 500, "jobs": [{"name": "x"}] * (50 if page == 1 else 9)}
    P.run_jobs(P.Asker(60, ask), 1)
    left.set()
    time.sleep(0.3)
    assert max(asked.count(p) for p in set(asked)) == 1, sorted(asked)


# ---------------------------------------------------------------------------------- 5. the whole program

DRIVER = r'''
import json, os, sys, time
sys.path.insert(0, sys.argv[1])
import ci_layout, ci_precheck as P
for n in ("check_counts", "check_groups", "check_functions", "check_compat", "check_tasks"):
    exec(f"def {n}(*a, **k): return []\nP.{n} = {n}")
P.check_tour_versions = P.check_versions = lambda *a, **k: ([], [])
P.check_next = lambda *a: ([], [])
P._timed_part.__globals__.update({n: getattr(P, n) for n in ("check_next",)})
P.full_plan = lambda: {"pytest": [{"label": "1", "files": "a", "minutes": 1}], "realapp": [], "demo": [], "windows": [], "target": 5,
                       "jobs": [{"kind": "pytest", "name": "1", "minutes": 1.0}]}
P.cancel_own_run = lambda run: sys.exit("would cancel")
P.current_claim = lambda *a: {"branch": "other", "task": "1", "version": "0.2.1"}
P.lane_decision = lambda *a, **k: (None, "not here")
P.CALL_LIMIT, P.DECIDE_LIMIT, P.COUNT_LIMIT, P.AFTER_LIMIT = json.loads(sys.argv[2])
print("start", time.time(), flush=True)
rc = P.main(["--github", "--event", "push", "--ref", "refs/heads/" + sys.argv[3], "--sha", "HEAD", "--before", "", "--run", "9"])
print("main done", time.time(), flush=True)
sys.exit(rc)
'''


@pytest.mark.parametrize("gh,branch", [("sleep 25", "x"), ("trap '' TERM; echo '{'; exec sleep 25", "main"),
                                       ("echo 'HTTP 502' >&2; exit 1", "x"), ("echo '<html>'", "x"),
                                       ("echo '[]'", "main"), ("echo '{}'", "x")])
def test_the_program_ends_whatever_gh_does(tmp_path, gh, branch):
    """The real program with a made-up ``gh``: silent (also with a child that keeps the pipe open), errors, rubbish. It ends
    within its limits, passes, and tests everything. (``null`` for the list of releases stops it, as before 0909.)"""
    p = tmp_path / "gh"
    p.write_text(f"#!/bin/sh\n{gh}\n")
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    out = tmp_path / "out.txt"
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "GITHUB_OUTPUT": str(out), "GH_TOKEN": "none"}
    env.pop("GITHUB_STEP_SUMMARY", None)
    r = subprocess.run([sys.executable, "-c", DRIVER, TOOLS, json.dumps([0.5, 1.0, 1.0, 0.5]), branch], env=env, timeout=30,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    ended = time.time()
    assert r.returncode == 0, r.stdout[-3000:]
    start = float(re.search(r"^start ([\d.]+)", r.stdout, re.M).group(1))
    assert ended - start < 0.5 + 1 + 1 + 0.5 + 4, r.stdout[-3000:]
    got = dict(x.split("=", 1) for x in out.read_text().splitlines())
    assert got["mode"] == "full" and json.loads(got["pytest"]) and got["build"] == "true"
    assert json.loads(got["par"])["pytest"] == 1


@pytest.fixture
def quick_main(monkeypatch, tmp_path):
    """main() in this process, its checks quick and quiet; ``run(ask)`` gives (exit code, what it wrote for GitHub)."""
    for name in ("check_counts", "check_groups", "check_functions", "check_compat", "check_tasks"):
        monkeypatch.setattr(P, name, lambda *a, **k: [])
    for name in ("check_tour_versions", "check_next"):
        monkeypatch.setattr(P, name, lambda *a, **k: ([], []))
    monkeypatch.setattr(P, "current_claim", lambda *a, **k: None)
    monkeypatch.setattr(P, "cancel_own_run", lambda run: True)
    monkeypatch.setattr(P, "decide_plan", lambda *a, **k: ("full", "9", "test", None))
    monkeypatch.setattr(P, "full_run_warnings", lambda *a, **k: [])
    monkeypatch.setattr(P, "full_plan", lambda: {"pytest": [{"label": "1"}], "realapp": [], "demo": [], "windows": [], "target": 5,
                                                 "jobs": [{"kind": "pytest", "name": "1", "minutes": 1.0}]})
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    out = tmp_path / "out.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))

    def run(ask):
        out.write_text("")
        monkeypatch.setattr(P, "gh_api", lambda path, limit=None: ask(path, limit if limit is not None else P.CALL_LIMIT))
        rc = P.main(["--github", "--event", "push", "--ref", "refs/heads/x", "--sha", "HEAD", "--run", "9"])
        return rc, dict(x.split("=", 1) for x in out.read_text().splitlines())
    return run


def releases(path, limit):
    return [{"tag_name": "v0.0.1", "prerelease": False}] if "/releases" in path else {"workflow_runs": []}


@pytest.mark.parametrize("name", ["check_counts", "check_groups", "check_functions", "check_next", "check_compat"])
def test_a_problem_any_check_finds_still_fails_the_run(quick_main, monkeypatch, capsys, name):
    assert quick_main(releases)[0] == 0
    said = ["something is wrong"]
    monkeypatch.setattr(P, name, lambda *a, **k: (said, []) if name == "check_next" else said)
    rc, got = quick_main(releases)
    assert rc == 1 and got["mode"] == "failed" and "::error title=Precheck::something is wrong" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["check_counts", "check_groups", "check_functions", "check_next", "full_plan"])
def test_a_check_that_breaks_fails_the_run_and_one_whose_process_dies_is_done_again(quick_main, monkeypatch, name):
    me = os.getpid()
    good = getattr(P, name)

    def dies(*a, **k):
        if os.getpid() != me:
            os._exit(3)
        return good(*a, **k)
    monkeypatch.setattr(P, name, dies)
    assert quick_main(releases)[0] == 0

    def breaks(*a, **k):
        raise ZeroDivisionError("broken check")
    monkeypatch.setattr(P, name, breaks)
    with pytest.raises(ZeroDivisionError):
        quick_main(releases)


def test_a_slow_answer_about_the_pinned_pack_never_fails_the_run(quick_main, monkeypatch, tmp_path):
    """A REAL FAULT of 0909's first version. The release list and the question for the pinned pack's release share CALL_LIMIT seconds. When the list took most of
    them the second question is cut off, and check_pin says "not on GitHub": the run is RED though the pack is there. Before
    0909 slow answers only took longer. (Asleep until installer/assets_pin.json exists; the repository has far more than
    100 releases, so the pinned one is asked for by its tag.)"""
    import assets_check
    pin = tmp_path / "pin.json"
    pin.write_text("{}")
    monkeypatch.setattr(P, "ASSETS_PIN", str(pin))
    monkeypatch.setattr(P, "real_pack_wanted", lambda *a: False)
    monkeypatch.setattr(assets_check, "read_pin", lambda path: ({"tag": "assets-1.0.0"}, []))
    monkeypatch.setattr(P, "CALL_LIMIT", 0.6)

    def ask(path, limit):
        took = 0.4 if "/releases" in path else 0                                # each answer well within CALL_LIMIT
        time.sleep(min(took, limit))
        if took > limit:
            raise RuntimeError("no answer")
        if path.endswith("/releases/tags/assets-1.0.0"):
            return {"tag_name": "assets-1.0.0", "prerelease": True}
        return releases(path, limit)
    rc, got = quick_main(ask)
    assert rc == 0, got


def test_releases_that_were_read_are_compared_even_when_the_pack_question_breaks(quick_main, monkeypatch, tmp_path):
    """A REAL FAULT of 0909's first version (before it the program stopped there, red). The list came, the question for the pinned pack's release gives rubbish (a ValueError): the version is still compared
    with the releases that WERE read."""
    import assets_check
    pin = tmp_path / "pin.json"
    pin.write_text("{}")
    monkeypatch.setattr(P, "ASSETS_PIN", str(pin))
    monkeypatch.setattr(P, "real_pack_wanted", lambda *a: False)
    monkeypatch.setattr(assets_check, "read_pin", lambda path: ({"tag": "assets-1.0.0"}, []))
    told = []
    monkeypatch.setattr(P, "check_versions", lambda *a, released, **k: told.append(set(released)) or ([], []))

    def ask(path, limit):
        if "/releases/tags/" in path:
            raise ValueError("Expecting value: line 1 column 1")
        return releases(path, limit)
    quick_main(ask)
    assert told == [{"0.0.1"}]


# ---------------------------------------------------------------------------------- 6. Asker, SideBySide, Clock

def test_asker_from_many_threads():
    now, most, lock = [0], [0], threading.Lock()

    def ask(path, limit):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.01)
        with lock:
            now[0] -= 1
        if path.endswith("3"):
            raise RuntimeError("502")
        return [path]
    a = P.Asker(30, ask)
    parts = [a, a.part(30), a.part(30).part(30)]
    got, threads = [], [threading.Thread(target=lambda i=i: got.append((i, answer(parts[i % 3], f"q{i}")))) for i in range(120)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert most[0] == P.AT_ONCE and len(a.calls) == 120 and len(a.round[0]) == 120 - 12
    assert all(r == (("error", "RuntimeError") if str(i).endswith("3") else ("ok", [f"q{i}"])) for i, r in got)
    assert sum(not ok for _s, _p, ok in a.calls) == 12
    n = len(a.calls)
    assert parts[1]("q0") == ["q0"] and len(a.calls) == n                     # kept, for every part
    assert answer(parts[2], "q3") == ("error", "RuntimeError") and len(a.calls) == n + 1      # a failure is not kept
    parts[1].again()
    a("q0")
    assert len(a.calls) == n + 2


def test_asker_budget():
    given = []
    a = P.Asker(0.3, lambda path, limit: given.append(limit) or path)
    assert a("x") == "x" and 0.2 < given[0] <= 0.3
    assert P.Asker(1e6, lambda path, limit: limit)("x") == P.CALL_LIMIT        # never longer than CALL_LIMIT
    late = a.part(-1)
    assert late("x") == "x"                                                    # an answer that is there needs no time
    with pytest.raises(RuntimeError, match="used up"):
        late("y")
    assert len(given) == 1
    late.again(30)                                                             # the wait for a docs run is given back
    assert late("x") == "x" and len(given) == 2


def test_an_answer_is_not_spoiled_by_who_reads_it():
    """The kept answer is handed out again and again: reading a run's jobs must not change it."""
    a = P.Asker(30, lambda path, limit: {"total_count": 60, "jobs": [{"n": path}] * (50 if "&page=1" in path else 10)})
    first = P.run_jobs(a, 1)
    first.clear()
    assert len(P.run_jobs(a, 1)) == 60 and len(a.calls) == 2


def test_the_wait_for_a_docs_run_asks_anew_each_time(in_repo):
    c = in_repo.c
    gh = all_green(in_repo, ["g1"])
    gh.jobs[1] = ("docs", jobs_of(random.Random(1), "docs"), 95)
    asker = P.Asker(3600, gh)
    got = decide(P, gh, ("push", "work", "g2", "g1"), in_repo, asker)
    assert got[0] == "docs" and gh.clock == 120
    assert sum(f"head_sha={c['g1']}" in p for p in gh.asked) == 5
    gh = all_green(in_repo, ["g1"])
    gh.jobs[1] = ("docs", jobs_of(random.Random(1), "docs"), 1e9)              # it never ends: 6 minutes, then on
    assert decide(P, gh, ("push", "work", "g2", "g1"), in_repo, P.Asker(3600, gh))[0] == "lane"
    assert gh.clock == P.WAIT_LIMIT


def _part_a(x):
    time.sleep(0.15)
    return ["a", x, os.getpid()]


def _part_b():
    return (["b"], {"note": {1, 2}}, os.getpid())


def _part_raises():
    raise KeyError("why")


def _part_exits():
    sys.exit("stop")


@pytest.fixture
def parts(monkeypatch):
    for f in (_part_a, _part_b, _part_raises, _part_exits):
        monkeypatch.setattr(P, f.__name__, f, raising=False)


@pytest.mark.parametrize("wide,cores", [(True, 4), (True, 2), (True, 1), (True, None), (False, 4)])
def test_side_by_side_gives_each_check_its_own_result(parts, monkeypatch, capsys, wide, cores):
    monkeypatch.setattr(os, "cpu_count", lambda: cores)
    clock = P.Clock()
    s = P.SideBySide({"_part_a": (7,), "_part_raises": (), "_part_b": (), "_part_exits": ()}, clock, wide)
    try:
        b = s.result("_part_b")
        a = s.result("_part_a")
        assert a[:2] == ["a", 7] and b[:2] == (["b"], {"note": {1, 2}})
        assert (a[2] != os.getpid()) is bool(wide and (cores or 1) > 1)
        with pytest.raises(KeyError, match="why"):
            s.result("_part_raises")
        with pytest.raises(SystemExit):
            s.result("_part_exits")
    finally:
        s.close()
    assert [n for n, _ in clock.rows] == ["_part_b", "_part_a"] and clock.rows[1][1] >= 0.15
    assert capsys.readouterr().out.count("time ") == 2


def test_a_machine_that_cannot_start_the_processes_still_checks(parts, monkeypatch):
    """A REAL FAULT of 0909's first version. No room for another process, or the first one died before all were handed out:
    the checks run here instead, as they do when a process dies later."""
    class Broken:
        def __init__(self, *a, **k):
            pass

        def submit(self, *a):
            raise P.futures.process.BrokenProcessPool("a child process terminated abruptly")

        def shutdown(self, **k):
            pass
    assert P.futures.ProcessPoolExecutor                                       # loads futures.process
    monkeypatch.setattr(P.futures, "ProcessPoolExecutor", Broken)
    s = P.SideBySide({"_part_b": ()}, P.Clock(), True)
    assert s.result("_part_b")[0] == ["b"]


def test_the_clock_says_a_part_that_failed_too(capsys):
    c = P.Clock()
    with pytest.raises(ValueError):
        with c.part("bad part"):
            raise ValueError
    assert "bad part" in capsys.readouterr().out
    assert "every part under 1" in c.summary([])
    c.rows.append(("slow part", 12.3))
    line = c.summary([(1.0, f"repos/{P.REPO}/actions/runs/1/jobs?per_page=50", True), (9.0, "orgs/x/repos", False)])
    assert "slow part 12" in line and "2 questions" in line and "1 without an answer" in line and "slowest 9.0 s (orgs/x/repos)" in line
