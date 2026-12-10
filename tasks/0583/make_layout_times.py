"""Task 0583: writes tools/ci_layout_times.json from the measured logs (real_app_times.json) and the job logs' pytest
--durations lines: per real-app test, per PC-check line id (Full on Linux and Windows, Heavy, tour stops), the slow
single pytest tests. The slowest of the measured runs is kept (as ci_times.json does)."""
import ast, glob, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOGS = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/746484079025/scratchpad/logs"


def line_titles(path):
    out = {}
    for n in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
        if isinstance(n, ast.FunctionDef):
            for d in n.decorator_list:
                if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "line" and len(d.args) > 1:
                    req = next((k.value for k in d.keywords if k.arg == "requires"), None)
                    reqs = [e.value for e in getattr(req, "elts", [])] if req is not None else []
                    out[d.args[1].value] = {"id": d.args[0].value, "requires": reqs}
    return out


def stops():
    tree = ast.parse(open(os.path.join(ROOT, "fresing_render/blender/tour.py"), encoding="utf-8").read())
    consts = {t.id: n.value.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
              for t in n.targets if isinstance(t, ast.Name)}
    out = []
    for n in tree.body:
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "stop":
            a = n.value.args[2]
            s = a.value if isinstance(a, ast.Constant) else consts.get(getattr(a, "id", ""), "?")
            out.append((n.value.args[0].value, s))
    return out


def main():
    rt = json.load(open(os.path.join(os.path.dirname(__file__), "real_app_times.json"), encoding="utf-8"))
    titles = line_titles(os.path.join(ROOT, "fresing_render/pccheck/checks.py"))
    titles.update(line_titles(os.path.join(ROOT, "fresing_render/pccheck/heavy.py")))
    st = stops()
    lines, win, unknown = {}, {}, []
    for where, src, dst in (("linux", rt["pccheck_lines"]["linux"], lines), ("windows", rt["pccheck_lines"]["windows"], win)):
        for title, secs in src.items():
            m = re.match(r"(\d+)\. ", title)
            if m and int(m.group(1)) <= len(st):
                i = "tour." + st[int(m.group(1)) - 1][0]
            elif title == "Make the Learning hub":
                i = "tour.build"
            elif any(t[:120] == title for t in titles):
                i = next(v["id"] for t, v in titles.items() if t[:120] == title)
            else:
                unknown.append(title); continue
            dst[i] = max(dst.get(i, 0), max(secs))
    big = {}
    for f in glob.glob(os.path.join(LOGS, "*", "Linux_-_test_suite_*.log")):
        for l in open(f, encoding="utf-8-sig", errors="replace"):
            m = re.match(r"^\S+ ([\d.]+)s\s+(call|setup)\s+(tests/\S+)", l)
            if m and float(m.group(1)) >= 20:
                node = m.group(3)
                big[node] = max(big.get(node, 0), float(m.group(1)))
    out = {"_about": "task 0583 prototype: measured in runs 48324868298, 48334295083, 48350710028 (9 Dec 2026), the "
                     "slowest of the three; real_app = seconds per real-app test (ci_real_app.py's own line), pcc_linux / "
                     "pcc_windows = seconds per PC-check line id (Full, Heavy, tour.<stop>), requires = each line's "
                     "requires=, tour_sets = each stop's set, pytest_big = single pytest tests (call or setup) >= 20 s",
           "real_app": {k: max(v) for k, v in rt["tests"].items()},
           "real_app_setup": max(rt["setup"]),
           "pcc_linux": dict(sorted(lines.items())), "pcc_windows": dict(sorted(win.items())),
           "requires": {v["id"]: v["requires"] for v in titles.values() if v["requires"]},
           "tour_sets": {"tour." + a: b for a, b in st},
           "pytest_big": dict(sorted(big.items(), key=lambda kv: -kv[1]))}
    p = os.path.join(ROOT, "tools", "ci_layout_times.json")
    json.dump(out, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(p, "lines linux", len(lines), "windows", len(win), "unknown titles", len(unknown), unknown[:8],
          "big tests", len(big))


main()
