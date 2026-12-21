"""Task 0788 (prototype): every test file in a process of its own – own home, settings, caches and temp folder –, N at a
time. No file sees what another left, in memory or on disk, so what it uses is recorded whole and its order is no input.

    python tools/testsel/each.py [-n 4] [--junit out.xml] [--rec folder] tests/test_a.py tests/test_b.py … [-- pytest options]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def one(file, opts, rec="", keep_home=False):
    """(file, exit code, seconds, output, junit root or None, processor seconds)"""
    work = tempfile.mkdtemp(prefix="fr_each_")
    try:
        env = dict(os.environ, FR_EACH="1", TMPDIR=os.path.join(work, "tmp"), HOME=os.path.join(work, "home"),
                   BLENDER_USER_RESOURCES=os.path.join(work, "blender"))
        for k in ("TMPDIR", "HOME", "BLENDER_USER_RESOURCES"):
            os.makedirs(env[k])
        env.setdefault("FRESING_TEST_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "fresing-tests"))
        env.pop("PYTEST_XDIST_WORKER", None)
        if rec:
            env.update(FR_DEPS_OUT=rec, FR_DEPS_ROOT=ROOT, FR_DEPS_TEST="T:" + file)
        x = os.path.join(work, "junit.xml")
        t0 = time.time()
        out = os.path.join(work, "out.txt")
        with open(out, "wb") as fh:
            p = subprocess.Popen([sys.executable, "-m", "pytest", file, "-q", "-rfE", "--disable-warnings", "-p",
                                  "no:cacheprovider", "--junitxml=" + x, *opts], cwd=ROOT, env=env, stdout=fh,
                                 stderr=subprocess.STDOUT)
            _pid, st, ru = os.wait4(p.pid, 0)            # processor time of the file with every program it waited for
            p.returncode = os.waitstatus_to_exitcode(st)
        root = ET.parse(x).getroot() if os.path.isfile(x) else None
        with open(out, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        return file, p.returncode, time.time() - t0, text, root, ru.ru_utime + ru.ru_stime
    finally:
        shutil.rmtree(work, ignore_errors=True)


def run(files, n=4, junit="", rec="", opts=()):
    """The files, ``n`` at a time in the order given; 0 = all green."""
    bad, suites = [], ET.Element("testsuites")
    with ThreadPoolExecutor(n) as ex:
        for f, code, secs, text, root, cpu in ex.map(lambda f: one(f, list(opts), rec), files):
            print(f"FREACH {f} {'ok' if code in (0, 5) else 'FAILED'} {secs:.1f} {cpu:.1f}", flush=True)
            if code not in (0, 5):
                bad.append(f)
                print(text[-6000:], flush=True)
            for s in (root if root is not None else []):
                suites.append(s)
    if junit:
        os.makedirs(os.path.dirname(os.path.abspath(junit)), exist_ok=True)
        ET.ElementTree(suites).write(junit, encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    o = a[a.index("--") + 1:] if "--" in a else []
    a = a[:a.index("--")] if "--" in a else a
    kw = {}
    for flag, name, conv in (("-n", "n", int), ("--junit", "junit", str), ("--rec", "rec", str)):
        if flag in a:
            i = a.index(flag)
            kw[name] = conv(a[i + 1])
            del a[i:i + 2]
    sys.exit(run(a, opts=o, **kw))
