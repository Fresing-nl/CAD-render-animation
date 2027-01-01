"""Task 0902: which rider of a red merge train breaks the failing test? Each one alone, side by side.

On 25 Dec 2026 one new test stopped the train about eight times, each time because of ONE rider whose own run had been
green before that test existed. ``after_red`` names a task only when a failing test is one of its own lane tests, so the
train halved itself or said "looks like main or the test", and 30 – 43 tasks waited for hours.

When a red train's failing tests are few and quick (pytest, by their recorded times), the train (tools/merge_train.py
``_red``) starts the workflow ``.github/workflows/merge-train-search.yml``: one small job for ``main`` alone and one for
``main`` + each rider alone, only those tests, 10 minutes at most. Its end wakes the train, which reads the answers:

  * a test that passes on main and fails with a rider alone -> that rider goes back, with the test's own first error
    line; the others ride again at once, together;
  * it fails on main alone -> main or the test, the train's old way; it fails with nobody alone (two tasks together
    make it), with everybody alone, or only now and then -> the old way too.

One failure with a rider is enough when main's job says the test passes there (task 1022) – unless the rider's own second look says
otherwise: its job that sees a test fail runs it on plain main on the SAME machine (a slow
or odd runner fails there too) and then once more with the rider: fail, pass, fail. Main's job runs each test twice, and
also on main with an empty task merged into it – the numbers a train writes (version, CHANGELOG) alone must not fail it.

Task 1022 (30 Dec 2026: the search 52788806016 had seen one task red and main green – and all it handed over was "stopped
after 8 min"): only the failing CASES run (``test_b[diesel_fast]``, 4 s, not its 83 cases, 6 minutes), every test gets its
first try before any gets its second, and the job writes down what it knows after EACH try. Time over: what it wrote
last counts – red with one rider and green on main is enough. A job that knows nothing is ``unknown``, never "passes".

    python tools/train_search.py --who 0859g --sha <its green commit> --main <main> --tests '["tests/test_a.py::test_b[x y]"]'
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOW = "merge-train-search.yml"
TITLE = "Merge train search: run "                 # the workflow's run-name + "<run id>/<attempt>": how it is found again
MAIN = "main"
MOST = 5                                           # so many failing tests at most
QUICK_S = 100.0                                    # and so many seconds of them together (each runs 2 – 4 times)
WORK_S = 480.0                                     # a job works so long, then says what it knows (its limit: 10 min)
MAX_MIN = 12.0                                     # a search older than this is not waited for (no runner came)
SAID = "== SEARCH "                                # the job's answer, one line of JSON behind it
TEST_ID = re.compile(r"tests/[\w/.-]+\.py(?:(?:::\w+)+(?:\[[^\r\n]*\])?)?\Z")
FAILED = re.compile(r"(?m)^(?:\S+\s+)?(?:FAILED|ERROR) (tests/[\w/.-]+\.py(?:(?:::\w+)+(?:\[.*?\](?=\s-\s|\s*$))?)?)")
LONG_S = 20.0                                      # a single test over this has a time of its own (ci_status.BIG_SECS)
SHA = re.compile(r"[0-9a-f]{40}\Z")
EMPTY = "0000"                                     # the empty task of main's job
SINCE = re.compile(r'\bsince="\d+(?:\.\d+)+"')


# ------------------------------------------------------------------------------------------- the train's side

def recorded_seconds(test: str, root: str = ROOT) -> float:
    """What the test took at most when times were recorded: its own time when it is a long one, else its file's (0 =
    nothing recorded yet, a new file: the job's clock is the limit)."""
    def read(name):
        try:
            with open(os.path.join(root, "tools", name), encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return {}
    file = test.split("::")[0]
    whole = float(read("ci_times.json").get("pytest_files", {}).get(file, 0))
    big = {k: float(v) for k, v in read("ci_layout_times.json").get("pytest_big", {}).items() if k.startswith(file + "::")}
    if "::" not in test or not big and "[" not in test:
        return whole
    if "[" in test:                                          # one case: its own time, else it is a short one
        return big.get(test, min(LONG_S, max(0.0, whole - sum(big.values()))))
    own = [v for k, v in big.items() if k.split("[")[0] == test]
    return sum(own) if own else max(0.0, whole - sum(big.values()))


def fewer(found: list[str]) -> list[str]:
    """At most ``MOST`` of the failing cases: the first of every test, then the second of every test, …"""
    by: dict[str, list[str]] = {}
    for x in found:
        by.setdefault(x.split("[")[0], []).append(x)
    turns = [v[n] for n in range(MOST) for v in by.values() if n < len(v)]
    return sorted(turns[:MOST]) if len(by) <= MOST else found


def wanted(log: str, root: str = ROOT) -> list[str]:
    """The failing pytest tests (task 1022: the failing cases) of a red run's logs when a search is worth it, else []: 1 … ``MOST`` of them, quick, none
    that needs the made demo project. A real-app or PC-check piece that failed as well is not searched for."""
    found = set(FAILED.findall(log))
    found -= {x for x in found if any(y.startswith((x + "::", x + "[")) for y in found)}   # named again without its test
    found = fewer(sorted(found))
    if not 1 <= len(found) <= MOST or not all(TEST_ID.match(x) for x in found):
        return []
    for f in {x.split("::")[0] for x in found}:
        try:
            with open(os.path.join(root, f), encoding="utf-8") as fh:
                if re.search(r"^\s*(?:from|import) demo_made\b", fh.read(), re.M):
                    return []
        except OSError:
            pass                                                             # a rider's own new file
    return sorted(found) if sum(recorded_seconds(x, root) for x in found) <= QUICK_S else []


def verdict(batch: list[str], tests: list[str], answers: dict) -> dict:
    """``answers`` = {who: {test: [state, words]}} (``answer_of``) -> {guilty: {task: (test, words)}, on_main: [tests that
    fail without any rider], alone: did every rider's job answer and none fails, cleared: [the riders that pass them all],
    unknown: [who gave no answer to a test – main too]}. A test counts against a rider only
    when main's job says it passes there (or main does not have it yet) and it is steady everywhere."""
    guilty, on_main = {}, []
    main = answers.get(MAIN, {})
    said = lambda who, t: (answers.get(who, {}).get(t) or ["?"])[0]
    nowhere = {t for t in tests if all(said(x, t) in ("absent", "?") for x in (MAIN, *batch))}      # nobody has run it (a name
    state = lambda who, t: "?" if t in nowhere else said(who, t)                                     # cut wrongly from a log)
    for t in tests:
        riders = {x: state(x, t) for x in batch}
        if state(MAIN, t) == "red" or MAIN in riders.values():
            on_main.append(t)
            continue
        if state(MAIN, t) not in ("green", "absent") or "shaky" in riders.values():
            continue
        red = [x for x, s in riders.items() if s == "red"]
        if 1 < len(red) == sum(s != "?" for s in riders.values()):       # whoever rides: no single task
            continue
        for x in red:
            guilty.setdefault(x, (t, answers[x][t][1]))
    alone = bool(main) and not guilty and not on_main and all(state(x, t) in ("green", "absent") for x in batch for t in tests)
    cleared = [x for x in batch if tests and all(state(x, t) in ("green", "absent") for t in tests)]
    unknown = [x for x in (MAIN, *batch) if any(state(x, t) == "?" for t in tests)]
    return {"guilty": guilty, "on_main": on_main, "alone": alone, "cleared": cleared, "unknown": unknown}


def unknown_words(found: dict, search_id) -> str:
    """What the train's line says of a search that named nobody and did not hear from everybody ('' = all answered)."""
    who = found.get("unknown") or []
    return (f" (the search {search_id} does not know: no answer from {', '.join(who)} – that is not \"nobody\")" if who else "")


def answer_of(log: str) -> tuple[str, dict]:
    """(who, {test: [state, words]}) from a search job's log: its last whole answer; ('', {}) = it gave none."""
    for ln in reversed(log.splitlines()):
        if ln.startswith(SAID):
            try:
                d = json.loads(ln[len(SAID):])
                return str(d["who"]), {str(t): [str(v[0]), str(v[1])] for t, v in d["tests"].items()}
            except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                continue                                   # cut off in the middle: the one before
    return "", {}


def inputs(run_key: str, main: str, tests: list[str], riders: dict[str, str]) -> dict[str, str]:
    """The workflow's inputs. ``riders`` = {task: its green commit}."""
    who = [{"who": MAIN, "sha": main}] + [{"who": t, "sha": s} for t, s in riders.items()]
    return {"train_run": run_key, "main": main, "tests": json.dumps(tests), "jobs": json.dumps(who)}


# ------------------------------------------------------------------------------------------- the job's side

class NoTime(Exception):
    pass


TRY_S = 120.0                                      # one try of a test takes so long at most, or 4 x its recorded time


def try_seconds(test: str) -> float:
    """A test that has no end is red, and leaves the others their time (task 1022)."""
    known = recorded_seconds(test)
    return max(60.0, 4 * known) if known else TRY_S


def words_of(out: str) -> str:
    """The test's own first error line."""
    m = re.search(r"(?m)^E\s+(\S.*)$", out) or re.search(r"(?m)^(?:FAILED|ERROR) \S+ - (.+)$", out)
    text = " ".join((m.group(1) if m else (out.strip().splitlines() or [""])[-1]).split())
    return text if len(text) <= 160 else text[:159] + "…"


def go(tree: str, test: str, end: float) -> tuple[str, str]:
    """One run of one test in ``tree`` -> ("green" | "red" | "absent" (not there), the words)."""
    left, most = end - time.monotonic(), try_seconds(test)
    if left < 5:
        raise NoTime
    env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_STEP_SUMMARY")}
    p = subprocess.Popen([sys.executable, "-m", "pytest", test, "-q", "-rfE", "--tb=short", "--disable-warnings",
                          "-p", "no:cacheprovider"], cwd=tree, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", start_new_session=True)
    try:
        said = p.communicate(timeout=min(left, most))[0]
    except subprocess.TimeoutExpired:
        said = None
    try:
        os.killpg(p.pid, signal.SIGKILL)               # it and all it started
    except OSError:
        pass
    if said is None:
        p.communicate()
        if left < most:
            raise NoTime
        return "red", f"it did not end in {most:.0f} s"
    print("\n".join("  | " + x for x in said.splitlines()[-25:]), flush=True)
    if p.returncode in (0, 5):
        return ("green", "") if p.returncode == 0 else ("absent", "")
    if p.returncode == 4 and re.search(r"(?m)^ERROR: (?:not found|file or directory not found): ", said):
        return "absent", ""
    return "red", words_of(said)


def judge_main(trees: list[str], test: str, end: float, unstamp=lambda: None):
    """main alone, twice, and with the empty task: any steady failure = "red", now and then = "shaky". ``unstamp`` takes
    the empty task's stamped entry out again: a test that fails only with that one is main's word against nobody.
    Yields what is known after each try; the last word counts."""
    first = go(trees[0], test, end)
    yield list(first)
    second = go(trees[0], test, end)
    if first[0] != second[0]:
        yield ["shaky", first[1] or second[1]]
        return
    yield list(second)
    if first[0] == "red" or len(trees) == 1:
        return
    empty = go(trees[1], test, end)
    if empty[0] != "red":
        return
    yield ["shaky", empty[1]]                                    # so long nobody is blamed for it
    unstamp()
    yield ["red" if go(trees[1], test, end)[0] == "red" else "shaky", empty[1]]


def judge_rider(rider: str, main: str, test: str, end: float):
    """main + the rider; red: plain main on this machine, then once more. Yields what is known after each try."""
    first = go(rider, test, end)
    yield list(first)
    if first[0] != "red":
        return
    if go(main, test, end)[0] == "red":
        yield [MAIN, first[1]]                                   # on this machine it fails without the rider too
    elif go(rider, test, end)[0] != "red":
        yield ["shaky", first[1]]


def _next_version(root: str, main: str) -> str:
    import stamps
    a = stamps.vtuple(stamps.version_of(stamps.show(main, stamps.MANIFEST, root)))
    return ".".join(map(str, (*a[:-1], a[-1] + 1)))


def _alone(root: str, tree: str, main: str, who: str, sha: str) -> str:
    """``main`` + one task in the worktree ``tree``, made as the train makes itself (a train of one). '' or why not."""
    import datetime as dt

    import merge_train as mt
    try:
        got = mt.build(main, [{"task": who, "branch": who, "sha": sha}], lambda: _next_version(root, main),
                       dt.date.today(), tree)
    except (mt.TrainError, mt.Later) as exc:
        return str(exc)
    return "" if got["merged"] else "; ".join([*got["back"].values(), *got["wait"].values()])


def _stamped(tree: str) -> str:
    """The first file of the function list with an entry's ``since=`` ('' = none)."""
    folder = "fresing_render/core/functions"
    for f in sorted(os.listdir(os.path.join(tree, folder))) if os.path.isdir(os.path.join(tree, folder)) else ():
        if f.endswith(".py") and f != "__init__.py":
            with open(os.path.join(tree, folder, f), encoding="utf-8", newline="") as fh:
                if SINCE.search(fh.read()):
                    return f"{folder}/{f}"
    return ""


def _empty_task(tree: str, main: str) -> str:
    """A commit on main with what a train writes, without a task: a What's new text and one entry of the function list
    stamped with the new version."""
    import merge_train as mt
    mt.git("checkout", "-q", "--detach", main, cwd=tree)
    os.makedirs(os.path.join(tree, "changes"), exist_ok=True)
    with open(os.path.join(tree, "changes", f"{EMPTY}.md"), "w", encoding="utf-8") as fh:
        fh.write("# Nothing\n\n- Nothing.\n")
    entry = _stamped(tree)
    if entry:
        with open(os.path.join(tree, entry), encoding="utf-8", newline="") as fh:
            text = fh.read()
        with open(os.path.join(tree, entry), "w", encoding="utf-8", newline="") as fh:
            fh.write(SINCE.sub('since="next"', text, count=1))
    mt.git("add", "changes", *([entry] if entry else []), cwd=tree)
    mt.git("commit", "-q", "-m", "an empty task", cwd=tree)
    return mt.git("rev-parse", "HEAD", cwd=tree).stdout.strip()


def say(got: dict) -> None:
    """The answer so far, one line: the last one in the log counts (``answer_of``)."""
    print(SAID + json.dumps(got, ensure_ascii=False), flush=True)


def search(root: str, who: str, sha: str, main: str, tests: list[str], seconds: float = WORK_S) -> dict:
    """The work of one job -> {who, tests: {test: [state, words]}, note}. A test that is missing in it: not known.
    Every test's first try comes before any second one; what is known is said after each."""
    import merge_train as mt
    end, out = time.monotonic() + seconds, {"who": who, "tests": {}, "note": ""}
    with tempfile.TemporaryDirectory(prefix="fr-search-") as d:
        plain, other = os.path.join(d, "main"), os.path.join(d, "with")
        for t in (plain, other):
            mt.git("worktree", "add", "-q", "--detach", t, main, cwd=root)
        def unstamp():
            entry = _stamped(plain)
            if entry:
                mt.git("checkout", "-q", main, "--", entry, cwd=other)
        try:
            why = _alone(root, other, main, EMPTY if who == MAIN else who, _empty_task(other, main) if who == MAIN else sha)
            if why:
                out["note"] = f"not merged with main alone: {why}"
                if who != MAIN:
                    return out
            turns = {t: judge_main([plain] if why else [plain, other], t, end, unstamp) if who == MAIN
                     else judge_rider(other, plain, t, end) for t in tests}
            while turns:
                for t in list(turns):
                    print(f"{who}: {t}", flush=True)
                    try:
                        out["tests"][t] = next(turns[t])
                        say(out)
                    except StopIteration:
                        del turns[t]
        except NoTime:
            missing = [t for t in tests if t not in out["tests"]]
            out["note"] = (f"stopped after {seconds / 60:.0f} min: "
                           + (f"nothing known of {', '.join(missing)}" if missing else "every test tried, not every one again"))
        finally:
            for t in (plain, other):
                mt.git("worktree", "remove", "--force", t, cwd=root, check=False)
            mt.git("worktree", "prune", cwd=root, check=False)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--who", required=True, help="main, or the rider's task number")
    ap.add_argument("--sha", required=True, help="the rider's green commit (main's for main)")
    ap.add_argument("--main", required=True, help="the commit of main the train rode on")
    ap.add_argument("--tests", required=True, help="the failing tests: a JSON list, or with a space between")
    a = ap.parse_args(argv)
    try:
        tests = [str(t) for t in json.loads(a.tests)] if a.tests.lstrip().startswith("[") else a.tests.split()
    except (ValueError, TypeError):
        tests = []
    if not (SHA.match(a.sha) and SHA.match(a.main) and tests and all(TEST_ID.match(t) for t in tests)):
        ap.error("two full commits and test names (tests/test_x.py::test_y) are needed")
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    say(search(ROOT, a.who, a.sha, a.main, tests))
    return 0


if __name__ == "__main__":
    sys.exit(main())
