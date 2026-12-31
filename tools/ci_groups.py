"""Which tests a run needs, and the lists the planner reads (task 0036; task 0583a).

Since task 0583a the jobs themselves are planned by `tools/ci_layout.py` (pytest files, real-app tests, pieces of the
PC check / Heavy / test tour and the Windows parts u / i / p / b packed into jobs of ~12 minutes by their recorded
times). This file keeps the test-file lists (`test_files`, `demo_files`, SKIPS_ON_GITHUB, `load_times`) and decides
WHICH tests a lane or catch-up run needs; the planner then packs them the same way as the full run.

    python tools/ci_groups.py --lane <file> …   # what a lane run of these files would run

Demo (task 0145): the test files that check the made demo project (they import `tests/demo_made.py`) run in a job of
their own, "demo 1", which makes the demo first (~1.5 min).

Order (task 0383): GitHub hands its runners to the jobs that wait in about the order they were queued, so every matrix
lists its slowest job first (`slowest_first`).

Lane runs (task 0171): a branch push whose version is not raised yet (the task is still being built) runs only the
jobs its changed files need: `lane_plan(files)` (`python tools/ci_groups.py --lane <file> …` prints it). A test file
or real-app test is picked when it names a changed module (its file name as a word: `web3d` for `blender/web3d.py`,
`ops_web3d.py`, `core/web3d.py`); shared files (`FULL_FILES`, `FULL_PREFIXES`) and a file that no test names give a
full run instead ("when in doubt, everything"). The PC check and the test tour are never part of a lane run (they
cover every module); they run in the full run that comes with the version raise.

Task 0400 – lane runs that happen and stay small (before it, 2 of 126 runs in two days were lane runs: nearly every
branch touched a shared file):
- a test names a module only as a whole word that is not part of a longer name (``matrix_world`` does not name
  ``world.py``), and first by an import or an attribute (``import measure``, ``measure.labels``); only when no test
  names it that way are plain mentions taken (``_strict`` / ``_names``);
- the files every task appends to (the function list, the test tour, the PC check, the CI files: ``LANE_REGISTRY``)
  run their own checks in a lane run too, without the real-app PC check and tour;
- ``fresing_render/__init__.py``, ``props.py`` and ``ui.py`` (``ADDITIVE_FILES``): a change that only adds (lines,
  or words to a line) runs the tests of the modules its new lines name plus ``ADDITIVE_TESTS`` (every bpy test
  registers the whole add-on); any other change there stays a full run. Needs the diff (``diff_of``);
- a file no test names is followed to the files that import it (two steps): their tests run;
- a real-app job of a lane run runs only the picked tests of its group (``only``), not the whole group.
"""

from __future__ import annotations

import functools
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TIMES = os.path.join(ROOT, "tools", "ci_times.json")
DEMO_MARK = "demo_made"                            # a test file that opens the shared made demo imports this module
NEW_FILE_SECS = 30.0
SELFTEST = "packaged self-test"
# Task 0248: test files that skip one test on GitHub's runners by design (each pytest group allows ONE skip,
# ``ci_pytest_summary.py --max-skipped 1``): Blender's meshopt bridge is not there; a crane class without a chart at
# its working pose. Never two of them in one group (a new test file shifted the split and put both in group 2).
SKIPS_ON_GITHUB = {"tests/test_web3d_keys.py", "tests/test_lifting_reach_independent.py",
                   "tests/test_web3d_film_blender.py",    # task 0279: no browser on the Linux runners
                   "tests/test_flex_avoid_independent.py",   # task 0298: one xfail (the summary counts it as a skip)
                   "tests/test_web3d_lead_blender.py",       # task 0310: no browser on GitHub's Linux (found by 0322)
                   "tests/test_web_tools.py",                # no node on GitHub's Linux (task 0368 met it beside 0298's)
                   "tests/test_compat_projects.py",          # task 0352: no kept test project yet (found by 0354)
                   "tests/test_weld_symbols_independent.py"}  # task 0766: one skip ("bounds is not called late"), always


SECS_MARK = re.compile(r"(?m)^SECS = (\d+(?:\.\d+)?)[ \t]*(?:#.*)?$")
MOST_SECS = 3600.0        # a file that states more, or 0, states nothing (a slip of the finger made 297 jobs)


def load_times(path: str = TIMES, root: str = ROOT) -> dict:
    """tools/ci_times.json; a test file not recorded yet counts with the seconds it states itself (``SECS = 40`` at its top,
    task 1022: in its own file, so two tasks never write the same line)."""
    try:
        with open(path, encoding="utf-8") as fh:
            times = json.load(fh)
    except (OSError, ValueError):
        return {}
    for f in without_time(times, root):
        with open(os.path.join(root, f), encoding="utf-8") as fh:
            said = SECS_MARK.findall(fh.read())        # the last one: a docstring may show how it is written
        if said and 0 < float(said[-1]) <= MOST_SECS:
            times.setdefault("pytest_files", {})[f] = float(said[-1])
    return times


def without_time(times: dict, root: str = ROOT) -> list[str]:
    """The test files ``times`` has no seconds for."""
    return [f for f in test_files(root) if f not in times.get("pytest_files", {})]


def test_files(root: str = ROOT) -> list[str]:
    """Every pytest file, as 'tests/test_x.py'."""
    return sorted(os.path.relpath(p, root).replace(os.sep, "/") for p in glob.glob(os.path.join(root, "tests", "test_*.py")))


def demo_files(files: list[str], root: str = ROOT) -> list[str]:
    """The files among ``files`` that check the shared made demo project (``import demo_made`` / ``from demo_made``)."""
    out = []
    for f in files:
        try:
            with open(os.path.join(root, f), encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        if f"import {DEMO_MARK}" in text or f"from {DEMO_MARK} import" in text:
            out.append(f)
    return out


def slowest_first(groups: list[dict]) -> list[dict]:
    """The groups with the most minutes first (task 0383); ties keep their order."""
    return sorted(groups, key=lambda g: -float(g.get("minutes") or 0.0))


# ---------------------------------------------------------------------------------------------- lane runs (task 0171)

# A change in one of these files touches every lane: the run is full.
FULL_FILES = {
    "fresing_render/__init__.py", "fresing_render/blender_manifest.toml", "fresing_render/blender/__init__.py",
    "fresing_render/core/__init__.py", "fresing_render/blender/props.py", "fresing_render/blender/ui.py",
    "fresing_render/blender/reimport.py", "fresing_render/blender/animation.py", "fresing_render/blender/handlers.py",
    "fresing_render/blender/tour.py", "fresing_render/blender/build.py", "fresing_render/blender/ops_tour.py",
    "fresing_render/blender/ui_tour.py", "fresing_render/core/functions/__init__.py",
    "tools/build_release.py", "tools/release_tools.py", "tools/requirements-dev.txt", "tools/web_setup.sh",
    "tests/conftest.py",
}
FULL_PREFIXES = ("fresing_render/pccheck/", "fresing_render/importer/", "installer/", "app_template/", ".github/",
                 "tools/ci_")
# Documents: no tests of their own, except these (the docs-mode checks)
DOC_TESTS = {"docs/": "tests/test_user_guide.py", "site/": "tests/test_site.py", "tools/build_site.py": "tests/test_site.py",
             "CHANGELOG.md": "tests/test_updates.py"}
NO_TESTS = ("TASKS.md", "tasks/", "CLAUDE.md", "README.md")
# Windows-only code: the lane run also builds the installer and runs the Windows parts u, i and p (task 0583a)
WINDOWS_FILES = {"fresing_render/update_helper.py", "fresing_render/selftest.py", "fresing_render/core/updates.py",
                 "fresing_render/appicon.py", "fresing_render/winexe.py", "fresing_render/queue_runner.py",
                 "fresing_render/blender/files.py", "fresing_render/blender/updates.py",
                 "fresing_render/blender/project_lock.py", "tools/update_test_blender.py", "tools/appicon_test.py"}
WINDOWS_MARK = re.compile(r"""os\.name\s*==\s*["']nt|sys\.platform|ctypes|CREATE_NO_WINDOW|winreg|creationflags""")
# Task 0356: the code the real assets pack's job checks (tests.yml "Linux - real assets pack"): a lane run that changes
# it runs that job too (once the pin exists – ci_precheck.real_pack_wanted)
REALPACK_FILES = {"fresing_render/core/assets_pack.py", "fresing_render/core/assets_registry.py", "tools/assets_check.py"}
REALPACK_TESTS = "tests/real_pack/"                        # the with-pack tests: only that job runs them
SELFTEST_FILES = {"fresing_render/selftest.py"}            # the packaged self-test runs in the lane run too
LANE_SKIP_REALAPP = {"pccheck", "pccheckheavy", "tour"}   # cover everything: full run only
# Task 0386: every catch-up (= every merge to main) runs the PC check (Full) and the test tour on the merged code – the
# owner often installs only every 4-10 updates. Task 0583a: in pieces of lines, like the full run.
CATCHUP_ALWAYS = ("pccheck", "tour")
LANE_WINDOWS = ("u", "i", "p")                     # task 0583a: the Windows parts of a lane / catch-up run with Windows code
# Task 0383: shared files that every feature task appends its own entries to (the function list, the test tour, the PC
# check, the CI counts). When MAIN brings one in a catch-up, it ran every test on main already; what is new is only its
# meeting with the branch, so it gets its own checks instead of a full run: (test files, real-app tests).
CATCHUP_REGISTRY = {
    "fresing_render/core/functions/__init__.py": ({"tests/test_functions.py", "tests/test_functions_split.py"}, set()),
    "fresing_render/blender/tour.py": ({"tests/test_tour.py", "tests/test_tour_clash.py", "tests/test_tour_versions.py",
                                        "tests/test_tour_split.py"}, {"tour"}),
    "fresing_render/blender/ops_tour.py": ({"tests/test_tour.py"}, {"tour"}),
    "fresing_render/blender/ui_tour.py": ({"tests/test_tour.py"}, {"tour"}),
}
TOUR_SETS = "fresing_render/blender/tour_sets/"    # task 0585d3: one file per test tour set – checked like tour.py
FUNCTION_FILES = "fresing_render/core/functions/"  # task 0585d2: one file per family of the function list – like __init__
CATCHUP_REGISTRY_PREFIXES = {
    TOUR_SETS: CATCHUP_REGISTRY["fresing_render/blender/tour.py"],
    FUNCTION_FILES: CATCHUP_REGISTRY["fresing_render/core/functions/__init__.py"],
    "fresing_render/pccheck/heavy": ({"tests/test_pccheck.py"}, {"pccheckheavy"}),
    "fresing_render/pccheck/": ({"tests/test_pccheck.py"}, {"pccheck"}),
    "tools/ci_": ({"tests/test_ci_tools.py"}, set()),
    ".github/": ({"tests/test_ci_tools.py"}, set()),
}


# Task 0400: in a LANE run the same shared files run their own pytest checks (no real-app PC check / tour: those cover
# every module and run with the full run at the end); a catch-up still runs the real-app ones too.
LANE_REGISTRY_FILES = set(CATCHUP_REGISTRY) | {"fresing_render/core/places.py"}
LANE_REGISTRY_EXTRA = {"fresing_render/core/places.py": ({"tests/test_places.py"}, set())}
# Task 0400: shared files every task adds its own rows to. A change that only ADDS is a lane run: the tests of the
# modules its new lines name, plus these (they register the whole add-on and check the panels and tooltips).
ADDITIVE_FILES = {"fresing_render/__init__.py", "fresing_render/blender/props.py", "fresing_render/blender/ui.py"}
ADDITIVE_TESTS = {"tests/test_blender.py", "tests/test_places.py", "tests/test_functions.py"}
IMPORT_HOPS = 2                                    # a file no test names: follow the files that import it this far
# Task 0585f: a module that declares a Settings section or preferences by a marker line (found by name at the start,
# so no test names it for that) also runs these checks in a lane run – two sections with one order on a page, a name
# declared twice, every page drawing (pattern on the file's text, test files)
LANE_MARKS = ((re.compile(r"^(SETTINGS_SECTIONS|SETTINGS_PAGES|PREFS)\s*[:=]", re.M),
               {"tests/test_settings_sections.py"}, "Settings sections / preferences"),
              # task 0880b: … and a module with settings of its own in the project (blender/module_props.py)
              (re.compile(r"\b(SCENE_PROPS|MAKER_PROPS|JOINT_PROPS|STEP_PROPS|CRANE_PROPS|WINCH_PROPS)\b"),      # (anywhere: the test says where it is not found)
               {"tests/test_module_props.py", "tests/test_compat_fields.py"}, "settings of its own in the project"))


def lane_registry(path: str) -> tuple[set, set] | None:
    """(test files, real-app tests) of a shared file in a lane run, None when it is not one of them."""
    if path in LANE_REGISTRY_EXTRA:
        return LANE_REGISTRY_EXTRA[path]
    reg = catchup_registry(path)
    return None if reg is None else (reg[0], set())


def added_only(diff: str) -> tuple[bool, set[str]]:
    """(the change only adds, the words of its added lines) for a unified diff (``git diff -U0``). Only adds: every
    removed line comes back as an added line holding all of its words (``CLASSES = a + b`` → ``CLASSES = a + b + c``).
    A diff of nothing (the file is the same) counts as adding nothing."""
    plus = [ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    minus = [ln[1:] for ln in diff.splitlines() if ln.startswith("-") and not ln.startswith("---")]
    words = lambda t: re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\S", t)
    pool = [list(words(p)) for p in plus]
    for m in minus:
        need = words(m)
        if not need:
            continue
        hit = next((i for i, w in enumerate(pool) if _contains(w, need)), None)
        if hit is None:
            return False, set()
    new: set[str] = set()
    for p in plus:
        new |= set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", p))
    return True, new


def _changed_lines(diff: str) -> str:
    """The added and removed lines of a unified diff (task 0400: a lane run builds and runs Windows part A only when
    the change itself touches Windows code, not every file that has some)."""
    return "\n".join(ln[1:] for ln in diff.splitlines()
                     if ln[:1] in "+-" and not ln.startswith(("+++", "---")))


def _contains(have: list[str], need: list[str]) -> bool:
    """Every word of ``need`` is in ``have``, as often (a line that grew keeps what it had)."""
    from collections import Counter
    h, n = Counter(have), Counter(need)
    return all(h[k] >= v for k, v in n.items())


def catchup_registry(path: str) -> tuple[set, set] | None:
    """(test files, real-app tests) for a registry-like shared file main brought in a catch-up, None for a core one."""
    if path in CATCHUP_REGISTRY:
        return CATCHUP_REGISTRY[path]
    return next((v for k, v in CATCHUP_REGISTRY_PREFIXES.items() if path.startswith(k)), None)


def _keys(path: str) -> set[str]:
    """The words a test uses for this file: its name, its stem, and for ops_x / ui_x also x."""
    base = os.path.basename(path)
    stem = base.rsplit(".", 1)[0]
    keys = {base, stem}
    for pre in ("ops_", "ui_"):
        if stem.startswith(pre) and len(stem) > len(pre):
            keys.add(stem[len(pre):])
    return {k for k in keys if len(k) >= 3}


WORD = re.compile(r"[A-Za-z0-9_]+")


@functools.lru_cache(maxsize=None)
def _words(text: str) -> frozenset:
    """Every word (letters, digits, _) of a text, worked out once per text."""
    return frozenset(WORD.findall(text))


def _may_name(text: str, key: str) -> bool:
    """Task 0909: False when no rule of ``_names`` / ``_strict`` can find ``key`` in the text – each of them wants the
    key standing by itself, so every word of it is a word of the text. Asked before the searches: a catch-up plan of a
    few hundred files searched ~1,400 texts for each of them, minutes of the precheck; this answer costs nothing."""
    return _words(key) <= _words(text)


def _names(text: str, keys: set[str]) -> bool:
    """The text mentions one of the keys as a name of its own (task 0400: ``matrix_world`` no longer names world.py)."""
    return any(_may_name(text, k) and re.search(rf"(?<![A-Za-z0-9_]){re.escape(k)}(?![A-Za-z0-9_])", text) for k in keys)


def _strict(text: str, keys: set[str]) -> bool:
    """The text uses one of the keys as a module (task 0400): an import of it, an attribute of it (``measure.x``),
    its file name (``measure.py``) or a quoted module name (``"measure"``, ``"blender.measure"`` – the real-app scripts'
    ``mod(...)``, ``importlib``)."""
    for k in keys:
        if not _may_name(text, k):
            continue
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


def _read(root: str, rel: str) -> str:
    try:
        with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def _importers(root: str, rel: str, sources: dict[str, str]) -> set[str]:
    """The source files that import the module ``rel`` (by its stem, as a module)."""
    stem = os.path.basename(rel).rsplit(".", 1)[0]
    if len(stem) < 3:
        return set()
    return {f for f, txt in sources.items() if f != rel and _strict(txt, {stem})}


def _sources(root: str) -> dict[str, str]:
    out = {}
    for base in ("fresing_render", "tools"):
        for dp, _dn, fn in os.walk(os.path.join(root, base)):
            for n in fn:
                if n.endswith(".py"):
                    rel = os.path.relpath(os.path.join(dp, n), root).replace(os.sep, "/")
                    out[rel] = _read(root, rel)
    return out


SPLIT_MARK = re.compile(r'(?m)^SPLIT_FROM = "(test_\w+)"')


def with_pieces(picked: set, texts: dict) -> set:
    """``picked`` and every test file cut from one of them (task 0877a: a long file in pieces, each names its origin in
    ``SPLIT_FROM``): what picked the whole file picks all of it."""
    got = set(picked)
    for f, txt in texts.items():
        m = SPLIT_MARK.search(txt)
        if m and f"tests/{m.group(1)}.py" in picked:
            got.add(f)
    return got


def lane_plan(files: list[str], root: str = ROOT, times: dict | None = None, extra: list[str] = (),
              catchup: bool = False, diff_of=None) -> dict:
    """What a lane run of these changed files needs.

    {"full": True, "why": [...]} when a shared file changed or a file is named by no test; else {"full": False,
    "why": [...], "pytest", "demo", "realapp", "windows": matrices of tools/ci_layout.py, "build": bool, "realpack": bool,
    "jobs": the planner's jobs with their minutes}.

    ``extra`` (task 0383, the catch-up): the branch's own changed files; of them only the test files and real-app test
    scripts are added (they ran green in the branch's full run, on the main it left). They never make the run full. ``catchup``: the plan
    always builds (the release takes the run's installer), and a plan with no test at all is still a plan (only the
    build and its documentation checks), not a full run.

    ``diff_of(path)`` (task 0400): the file's diff (``git diff -U0``) – needed to judge ADDITIVE_FILES; without it they
    stay a full run."""
    times = load_times() if times is None else times
    secs = times.get("pytest_files", {})
    tests = test_files(root)
    texts = {f: _read(root, f) for f in tests}
    sys.path.insert(0, os.path.join(root, "tools"))
    import ci_real_app
    scripts = {k: v[1] for k, v in ci_real_app.TESTS.items() if v[1] and k not in LANE_SKIP_REALAPP}
    script_text = {k: _read(root, os.path.join("tools", s)) for k, s in scripts.items()}
    picked: set[str] = set()
    real: set[str] = set()
    why: list[str] = []
    full: list[str] = []
    windows = selftest = realpack = False
    sources = None
    module_stems = {os.path.basename(p)[:-3] for d in ("blender", "core") for p in
                    glob.glob(os.path.join(root, "fresing_render", d, "*.py"))}
    for f in sorted(set(files)):
        realpack = realpack or f in REALPACK_FILES or f.startswith(REALPACK_TESTS)
        if f.startswith(REALPACK_TESTS):
            why.append(f"{f}: the real assets pack's job")
            continue
        if f in ADDITIVE_FILES and not catchup and diff_of is not None:
            only_adds, words = added_only(diff_of(f))
            if only_adds:
                mods = {w for w in words if w in module_stems}
                hit = {x for x in ADDITIVE_TESTS if x in texts}
                for m in sorted(mods):
                    hit |= {t for t, txt in texts.items() if _strict(txt, _keys(m + ".py"))}
                picked |= hit
                why.append(f"{f}: only adds ({', '.join(sorted(mods)[:4]) or 'no module named'}): "
                           f"{len(hit)} test file{'s' if len(hit) != 1 else ''}")
                continue
        if f in FULL_FILES or f.startswith(FULL_PREFIXES) or f in LANE_REGISTRY_FILES or f.startswith((TOUR_SETS, FUNCTION_FILES)):
            reg = catchup_registry(f) if catchup else lane_registry(f)
            if reg is None:
                if f in LANE_REGISTRY_FILES:           # not shared after all (places.py in a catch-up): as any file
                    pass
                else:
                    full.append(f"{f} is shared by every lane")
                    continue
            else:
                hit = {x for x in reg[0] if x in texts}    # its own checks; a tools/ci_x.py also the tests naming ci_x
                if f.startswith("tools/ci_"):
                    hit |= {x for x, txt in texts.items() if _names(txt, _keys(f))}
                picked |= hit
                real |= reg[1]
                why.append(f"{f} ({'main appends to it' if catchup else 'shared: its own checks'}): {len(hit)} test "
                           f"file{'s' if len(hit) != 1 else ''}"
                           + (f", real app {', '.join(sorted(reg[1]))}" if reg[1] else ""))
                continue
        if f in NO_TESTS or f.startswith(NO_TESTS):
            continue
        doc = next((t for k, t in DOC_TESTS.items() if f == k or (k.endswith("/") and f.startswith(k))), None)
        if f.endswith((".ps1", ".bat")) or f in WINDOWS_FILES or \
                (f.endswith(".py") and f.startswith(("fresing_render/", "tools/")) and WINDOWS_MARK.search(
                    _read(root, f) if diff_of is None or catchup else _changed_lines(diff_of(f)))):
            windows = True
            why.append(f"{f}: Windows code → build + Windows parts {', '.join(LANE_WINDOWS)}")
        selftest = selftest or f in SELFTEST_FILES
        if f in texts:                                     # a test file itself
            picked.add(f)
            why.append(f"{f}: itself")
            continue
        if f.endswith(".py") and f.startswith("fresing_render/"):
            text = None
            for mark, checks, what in LANE_MARKS:              # task 0585f: declared by a marker line
                text = _read(root, f) if text is None else text
                got = {t for t in checks if t in texts} if mark.search(text) else set()
                if got:
                    picked |= got
                    why.append(f"{f}: declares {what} → {', '.join(sorted(got))}")
        keys = _keys(f)
        hit = {t for t, txt in texts.items() if _strict(txt, keys)}
        hit_real = {k for k, txt in script_text.items() if _strict(txt, keys) or os.path.basename(f) == scripts[k]}
        how = ""
        if not hit and not hit_real:                   # no test uses it as a module: plain mentions
            hit = {t for t, txt in texts.items() if _names(txt, keys)}
            hit_real = {k for k, txt in script_text.items() if _names(txt, keys)}
            how = " (named in passing)" if hit or hit_real else ""
        if not hit and not hit_real and f.endswith(".py") and f.startswith(("fresing_render/", "tools/")):
            if sources is None:
                sources = _sources(root)
            seen, front = {f}, {f}
            for _ in range(IMPORT_HOPS):               # who imports it, and who imports them: their tests
                front = {i for x in front for i in _importers(root, x, sources)} - seen
                seen |= front
                for x in front:
                    hit |= {t for t, txt in texts.items() if _strict(txt, _keys(x))}
                    hit_real |= {k for k, txt in script_text.items() if _strict(txt, _keys(x))}
                if hit or hit_real:
                    how = f" (through {', '.join(sorted(os.path.basename(x) for x in front)[:3])}, which import it)"
                    break
        if doc:
            hit.add(doc)
        if not hit and not hit_real:
            if doc or (windows and f.endswith((".ps1", ".bat"))):
                continue
            full.append(f"{f} is named by no test")
            continue
        picked |= hit
        real |= hit_real
        why.append(f"{f}: {len(hit)} test file{'s' if len(hit) != 1 else ''}"
                   + (f", real app {', '.join(sorted(hit_real))}" if hit_real else "") + how)
    if full:
        return {"full": True, "why": full}
    for f in sorted(set(extra) - set(files)):             # the branch's own tests (catch-up): run them, nothing more
        hit = {f} if f in texts else set()
        hit_real = {k for k, s in scripts.items() if os.path.basename(f) == s and f == f"tools/{s}"}
        new, new_real = hit - picked, hit_real - real
        if new or new_real:
            picked |= new
            real |= new_real
            why.append(f"{f}: changed on this branch" + (f" (real app {', '.join(sorted(new_real))})" if new_real else ""))
    if catchup:
        new = set(CATCHUP_ALWAYS) - real
        real |= set(CATCHUP_ALWAYS)
        if new:
            why.append(f"every merge runs the PC check and the test tour: real app {', '.join(sorted(new))}")
    whole = with_pieces(picked, texts)
    if whole - picked:
        why.append(f"{len(whole - picked)} more pieces of files picked above (task 0877a)")
    picked = whole
    import ci_layout                                   # task 0583a: packed into jobs like the full run
    p = ci_layout.plan(times=times, root=root, pick={"pytest": sorted(picked), "real": sorted(real),
                                                     "windows": LANE_WINDOWS if windows else (), "selftest": selftest})
    plan = {"full": False, "why": why, "pytest": p["pytest"], "demo": p["demo"], "realapp": p["realapp"],
            "windows": p["windows"], "build": windows or catchup, "realpack": realpack, "jobs": p["jobs"]}
    if catchup:
        if not (plan["pytest"] or plan["demo"] or plan["windows"]) and real == set(CATCHUP_ALWAYS):
            plan["why"].append("no test file names what main brought: the build, its documentation checks, the PC "
                               "check and the test tour")
        return plan
    if not (plan["pytest"] or plan["demo"] or plan["realapp"] or plan["windows"] or plan["realpack"]):
        return {"full": True, "why": ["no test is named by the changed files: everything"]}
    return plan


def catchup_plan(main_files: list[str], branch_files: list[str], root: str = ROOT, times: dict | None = None) -> dict:
    """Task 0383: the catch-up run of a branch whose full run went green at G and which then merged main (and raised
    its version). What is new is only where main's changes meet the branch's: the tests that name a file main brought
    (as a lane run of those files – a shared one makes it full), plus every test file and real-app test the branch
    itself changed or added (``extra``), plus the build (the release takes this run's installer)."""
    return lane_plan(main_files, root, times, extra=branch_files, catchup=True)


def describe(plan: dict) -> list[str]:
    """Lines for the precheck's summary (a lane or a catch-up plan)."""
    if plan.get("full"):
        return [f"full: {w}" for w in plan["why"]]
    out = [f"why: {w}" for w in plan["why"]]
    out += [f"job Linux - test suite {g['label']}: ~{g['minutes']} min: {g['files']}" for g in plan["pytest"]]
    out += [f"job Linux - test suite {g['label']} (after the demo is made): ~{g['minutes']} min: {g['files']}"
            for g in plan["demo"]]
    out += [f"job Linux - real app {g['name']}: ~{g['minutes']} min: {g['what']}" for g in plan["realapp"]]
    out += [f"job Windows - install {p['name']}: {p['what']}" for p in plan["windows"]]
    if not plan["windows"]:
        out.append("the installer is built (the release takes it), no Windows job (no Windows code changed)"
                   if plan.get("build") else "no installer build, no Windows job (no Windows code changed)")
    if plan.get("realpack"):
        out.append("the assets pack code changed: the real assets pack's job runs (once a pin exists)")
    return out


def main() -> int:
    if sys.argv[1:2] == ["--lane"]:
        for line in describe(lane_plan(sys.argv[2:])):
            print(line)
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
