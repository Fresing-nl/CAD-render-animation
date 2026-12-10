"""Task 0583: per real-app test seconds (and the PC check's line seconds) from downloaded job logs.

python3 tasks/0583/real_app_times.py <log dir> ...   (each dir: the job logs of one run, from fetch_logs.sh)
Writes tasks/0583/real_app_times.json: {"tests": {key: [secs per run]}, "setup": [secs before the first test],
"pccheck_lines": {"linux"|"windows": {line title: [secs]}}}."""
import glob, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import ci_real_app  # noqa: E402

SCRIPT_KEY = {}
for k, v in ci_real_app.TESTS.items():
    SCRIPT_KEY.setdefault(v[1], []).append(k)
TS = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)")
DONE = re.compile(r"Z == (.*): (PASS|FAIL) - .*\((\d+) s\)\s*$")
LINE = re.compile(r"\[ *(OK|FAIL|SKIP|WARN)[^\]]*\] (.*?) \(([\d.]+) s\)")


def secs(a, b):
    from datetime import datetime
    f = "%Y-%m-%dT%H:%M:%S"
    return (datetime.strptime(b, f) - datetime.strptime(a, f)).total_seconds()


def main(dirs):
    out = {"tests": {}, "setup": [], "pccheck_lines": {"linux": {}, "windows": {}}, "unmapped": []}
    for d in dirs:
        for f in glob.glob(os.path.join(d, "Linux_-_real_app_*.log")):
            text = open(f, encoding="utf-8-sig", errors="replace").read().splitlines()
            first = TS.match(text[0]).group(1) if text and TS.match(text[0]) else None
            inst = next((l for l in text if "== installed in" in l), None)
            if first and inst:
                out["setup"].append(secs(first, TS.match(inst).group(1)))
            seen = {}
            for l in text:
                m = DONE.search(l)
                if not m:
                    continue
                title, s = m.group(1), float(m.group(3))
                sc = re.findall(r"\(([\w./ -]+\.py)[^)]*\)", title)
                keys = SCRIPT_KEY.get(sc[-1].split()[0] if sc else "", [])
                key = None
                if len(keys) == 1:
                    key = keys[0]
                else:                           # several tests share a script: match the title
                    key = next((k for k, v in ci_real_app.TESTS.items() if v[0][:60] == title[:60]), None)
                if not key:
                    out["unmapped"].append(title[:100]); continue
                out["tests"].setdefault(key, []).append(s)
            for l in text:
                m = LINE.search(l)
                if m and "[UITEST]" not in l:
                    out["pccheck_lines"]["linux"].setdefault(m.group(2)[:120], []).append(float(m.group(3)))
        for f in glob.glob(os.path.join(d, "Windows_-_install_A*.log")):
            txt = open(f, encoding="utf-8", errors="replace").read()
            i = txt.find("==> PC check:")
            for m in LINE.finditer(txt[i:] if i >= 0 else ""):
                out["pccheck_lines"]["windows"].setdefault(m.group(2)[:120], []).append(float(m.group(3)))
    p = os.path.join(os.path.dirname(__file__), "real_app_times.json")
    json.dump(out, open(p, "w"), indent=0, ensure_ascii=False)
    tests = sorted(out["tests"].items(), key=lambda kv: -max(kv[1]))
    print(f"{len(tests)} tests timed; set-up before the first test {min(out['setup']):.0f}–{max(out['setup']):.0f} s")
    print("unmapped:", out["unmapped"][:10])
    tot = sum(max(v) for _, v in tests)
    print(f"sum of the slowest of each: {tot / 60:.1f} min")
    for k, v in tests[:35]:
        print(f"  {k:16} {' '.join(f'{x:5.0f}' for x in v)}")


if __name__ == "__main__":
    main(sys.argv[1:])
