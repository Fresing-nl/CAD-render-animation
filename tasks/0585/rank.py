"""Task 0585: the hotspot table – per file (or shared entry), tasks that touched it, conflicted merges, tasks that hit
a conflict there, tasks that waited for it and the hours, ranked by tasks that conflicted or waited.

    python3 tasks/0585/rank.py > tasks/0585/rank.md      (needs hotspots.json; reads waits.py's output itself)
"""
import collections
import contextlib
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import waits  # noqa: E402

GROUPS = {  # one row per shared thing; files that always go together are one row
    "PC-check counters `MIN_LINES_FULL / HEAVY / TOUR` (tools/ci_check_pccheck.py)": ["tools/ci_check_pccheck.py"],
    "Real-app lists `MIN_CHECKS`, `GROUPS`, `TESTS` (tools/ci_real_app.py)": ["tools/ci_real_app.py"],
    "Version line + CHANGELOG heading (0584's – counted only)": ["CHANGELOG.md", "fresing_render/blender_manifest.toml",
                                                                  "fresing_render/__init__.py#version"],
    "Test tour stamps: `tour_versions.json` + `@tour_set(... changed=)` + stops (tour.py)": [
        "tests/data/tour_versions.json", "fresing_render/blender/tour.py"],
    "TASKS.md rows (the lead's file; workers change their row)": ["TASKS.md"],
    "Client view list `lock.ALLOWED` + its counter test": ["fresing_render/blender/lock.py",
                                                           "tests/test_workspaces_independent.py"],
    "Step kinds: animation.py / ui_motion.py / ops_motion.py": ["fresing_render/blender/animation.py",
                                                                "fresing_render/blender/ui_motion.py",
                                                                "fresing_render/blender/ops_motion.py"],
    "Settings: prefs.py + ui_settings.py (+ app_colour.py)": ["fresing_render/blender/prefs.py",
                                                              "fresing_render/blender/ui_settings.py",
                                                              "fresing_render/blender/app_colour.py"],
    "Function list `core/functions.py` (entries, id lists, since= / changed=)": ["fresing_render/core/functions.py"],
    "PC check `checks.py` / `heavy.py` / `stress.py` (end of file, since=)": ["fresing_render/pccheck/checks.py",
                                                                             "fresing_render/pccheck/heavy.py",
                                                                             "fresing_render/pccheck/stress.py"],
    "Function windows `form_window.WINDOWS / POPUPS`": ["fresing_render/blender/form_window.py"],
    "Registration: `__init__.py` imports + `CLASSES` chain (not the version)": ["fresing_render/__init__.py#code"],
    "ui_top.py (What's next card, tabs)": ["fresing_render/blender/ui_top.py"],
    "ui.py (2 Structure, 3 Looks, 5 Scene panels)": ["fresing_render/blender/ui.py"],
    "surroundings.py + core/sea.py": ["fresing_render/blender/surroundings.py", "fresing_render/core/sea.py"],
    "reimport.py (+ build.py) – model update": ["fresing_render/blender/reimport.py", "fresing_render/blender/build.py"],
    "core/part_types.py": ["fresing_render/core/part_types.py"],
    "User guide `docs/USER-GUIDE.md` (+ guide_questions.json)": ["docs/USER-GUIDE.md", "tests/data/guide_questions.json"],
    "CLAUDE.md (Things learned)": ["CLAUDE.md"],
    "Single-file waits: `paths.py`, `logic.py`, `ui_assets.py`, `ops_web3d.py`": [
        "fresing_render/blender/paths.py", "fresing_render/blender/logic.py", "fresing_render/blender/ui_assets.py",
        "fresing_render/blender/ops_web3d.py"],
    "props.py (saved settings)": ["fresing_render/blender/props.py"],
}


_KIND = {}


def init_kind(merge: str) -> set:
    """For a conflict in fresing_render/__init__.py: {"version"} and / or {"code"} – what its hunks hold."""
    if merge not in _KIND:
        import subprocess
        ps = subprocess.run(["git", "log", "-1", "--format=%P", merge], capture_output=True, text=True).stdout.split()
        tree = subprocess.run(["git", "merge-tree", "--write-tree", "--no-messages", *ps], capture_output=True,
                              text=True).stdout.split("\n")[0]
        txt = subprocess.run(["git", "show", f"{tree}:fresing_render/__init__.py"], capture_output=True, text=True).stdout
        kinds = set()
        for h in re.finditer(r"^<<<<<<< .*?\n(.*?)^>>>>>>> .*?$", txt, re.S | re.M):
            body = [l for l in h.group(1).splitlines() if l.strip() and not l.startswith("=======")]
            kinds.add("version" if all("__version__" in l for l in body) else "code")
        _KIND[merge] = kinds
    return _KIND[merge]


def wait_reasons():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        waits.main()
    out = []  # (task, hours, text)
    cur = None
    for line in buf.getvalue().splitlines():
        m = re.match(r"^(0\d{3}[a-z]?): ", line)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r"^\s+([\d.]+) h  (.*)$", line)
        if m and cur:
            out.append((cur, float(m.group(1)), m.group(2)))
    return out


def main():
    d = json.loads((HERE / "hotspots.json").read_text())
    touched = collections.defaultdict(set)
    for t, fs in d["tasks"].items():
        for f in fs:
            touched[f].add(t)
    reasons = wait_reasons()
    rows = []
    for title, files in GROUPS.items():
        plain = [f.split("#")[0] for f in files]
        tasks_touch = set().union(*(touched[f] for f in plain))
        conf_merges = set()
        conf_tasks = set()
        late = set()
        for c in d["conflicts"]:
            f = c["file"]
            for g in files:
                base, _, part = g.partition("#")
                if f != base:
                    continue
                if part and init_kind(c["merge"]) .isdisjoint({part}):
                    continue
                conf_merges.add(c["merge"])
                conf_tasks.add(c["task"])
                if c["date"] >= "2026-11-29":
                    late.add(c["merge"])
        names = {Path(f).name for f in plain}
        w_tasks, w_hours = set(), 0.0
        for task, hrs, text in reasons:
            named = {Path(n).name for n in re.findall(r"`([^`]+\.(?:py|md|json))`", text)}
            named |= set(re.findall(r"\b([a-z_]+\.py)\b", text))
            if named & names:
                w_tasks.add(task)
                w_hours += hrs
        rows.append((len(conf_tasks | w_tasks), title, len(tasks_touch), len(conf_merges), len(late), len(conf_tasks),
                     len(w_tasks), w_hours))
    rows.sort(key=lambda r: -r[0])
    print("| # | File / shared entry | tasks touching | conflicted merges (all / since 29 Nov) | tasks that hit a "
          "conflict | tasks that waited | hours waited |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for i, (_, title, nt, cm, cl, ct, wt, wh) in enumerate(rows, 1):
        print(f"| {i} | {title} | {nt} | {cm} / {cl} | {ct} | {wt} | {wh:.0f} |")


if __name__ == "__main__":
    main()
