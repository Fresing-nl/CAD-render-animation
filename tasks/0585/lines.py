"""Task 0585: WHAT tasks change in the shared files – one-line entries, counters, stamps or real edits.

    python3 tasks/0585/lines.py > tasks/0585/lines.txt

For every non-merge commit of the window (same as hotspots.py) and each hot file, the changed lines (-U0) are put
into kinds by a pattern per file. Per file and kind: how many tasks, how many lines added / removed.
"edit" = a hunk that removes lines (changes what is there); "insert" = a hunk that only adds lines.
"""
from __future__ import annotations

import collections
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from hotspots import REF, SINCE, UNTIL, task_of  # noqa: E402

KINDS: dict[str, list[tuple[str, str]]] = {
    "fresing_render/__init__.py": [("version", r"__version__"), ("register list", r"CLASSES|\bimport\b|^\s*\+|,\s*$")],
    "fresing_render/blender_manifest.toml": [("version", r"^version")],
    "CHANGELOG.md": [("entry", r".")],
    "fresing_render/core/functions.py": [("stamp since/changed", r"^\s*(since|changed)=|\b(since|changed)=\"0\.2"),
                                         ("new entry fn(...)", r"^\s*fn\(|^\s*(id|short|title|family|panel|fold|button|setting|guide|stops|lines|lesson|workspaces)="),
                                         ("id list line", r"^\s*\"[a-z_]+\.[a-z_0-9.]+\",")],
    "fresing_render/pccheck/checks.py": [("stamp since/changed", r"since=\"0\.2|changed=\"0\.2"),
                                         ("new line @line", r"^@line\(")],
    "tools/ci_check_pccheck.py": [("counter MIN_LINES_*", r"MIN_LINES_")],
    "tools/ci_real_app.py": [("MIN_CHECKS / GROUPS / TESTS entry", r"^\s*\"[a-z0-9_]+\"\s*:|^\s*\"[a-z0-9_]+\",|\"[a-z0-9_]+\", \"|^\s*\(\""),],
    "tests/data/tour_versions.json": [("stamp / fingerprint", r".")],
    "fresing_render/blender/tour.py": [("set stamp changed=", r"@tour_set\(.*changed="),
                                       ("stop stamp", r"since=\"0\.2|changed=\"0\.2"),
                                       ("new stop(...)", r"^\s*stop\(")],
    "tests/data/compat/fields.json": [("field entry", r".")],
    "fresing_render/blender/lock.py": [("ALLOWED / keys entry", r"\"fresing\.[a-z_0-9]+\"")],
    "fresing_render/blender/form_window.py": [("WINDOWS / POPUPS entry", r"\"fresing\.[a-z_0-9]+\"")],
    "tests/test_workspaces_independent.py": [("counter len(allowed) < N", r"len\(allowed\)")],
    "fresing_render/blender/props.py": [("new property", r"^\s*[a-z_0-9]+\s*:\s*(bpy\.props\.)?[A-Za-z]+Property\("),
                                        ("PropertyGroup / pointer", r"PointerProperty|CollectionProperty|class FR")],
    "docs/USER-GUIDE.md": [("anchor / heading", r"^<a id=|^#")],
    "CLAUDE.md": [("things learned bullet", r"^- ")],
    "TASKS.md": [("table row", r"^\|"), ("lane line", r"^- \*\*")],
    "tests/data/guide_questions.json": [("question", r".")],
}


def main():
    files = list(KINDS) + ["fresing_render/blender/ui.py", "fresing_render/blender/ui_motion.py",
                           "fresing_render/blender/ui_settings.py", "fresing_render/blender/prefs.py",
                           "fresing_render/blender/ui_top.py", "fresing_render/blender/handlers.py",
                           "fresing_render/blender/animation.py", "fresing_render/blender/reimport.py",
                           "fresing_render/blender/quiet.py", "fresing_render/blender/ops_motion.py",
                           "fresing_render/blender/logic.py", "fresing_render/pccheck/stress.py",
                           "fresing_render/pccheck/heavy.py", "tools/guide_screens.py"]
    raw = subprocess.run(["git", "log", REF, "--no-merges", f"--since={SINCE}", f"--until={UNTIL}",
                          "--format=\x01%H|%s", "-U0", "--no-renames", "--", *files],
                         capture_output=True, text=True).stdout
    tasks = collections.defaultdict(lambda: collections.defaultdict(set))
    lines = collections.defaultdict(lambda: collections.Counter())
    hunks = collections.defaultdict(lambda: collections.Counter())
    for block in raw.split("\x01")[1:]:
        head, _, body = block.partition("\n")
        task = task_of(head.split("|", 1)[1])
        if task in ("claim", "?"):
            continue
        for fpatch in re.split(r"^diff --git ", body, flags=re.M)[1:]:
            m = re.match(r"a/(\S+)", fpatch)
            f = m.group(1)
            for h in re.split(r"^@@[^\n]*\n", fpatch, flags=re.M)[1:]:
                rows = [l for l in h.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
                hunks[f]["edit" if any(l.startswith("-") for l in rows) else "insert"] += 1
                for l in rows:
                    kind = "other"
                    for name, pat in KINDS.get(f, []):
                        if re.search(pat, l[1:]):
                            kind = name
                            break
                    tasks[f][kind].add(task)
                    lines[f][kind + (" +" if l[0] == "+" else " -")] += 1
    for f in files:
        if f not in tasks:
            continue
        alltasks = set().union(*tasks[f].values())
        print(f"== {f}: {len(alltasks)} tasks; hunks insert-only {hunks[f]['insert']}, edit {hunks[f]['edit']}")
        for kind, ts in sorted(tasks[f].items(), key=lambda kv: -len(kv[1])):
            print(f"   {len(ts):4} tasks  {kind:34} +{lines[f][kind + ' +']:<6} -{lines[f][kind + ' -']}")


if __name__ == "__main__":
    main()
