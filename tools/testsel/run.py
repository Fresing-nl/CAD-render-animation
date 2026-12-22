"""Task 0788 (prototype): run the tests whose result can have changed; the others keep their last green result.

    python tools/testsel/run.py --store <folder> [-n 4] [--level names] [--plan] [--all] [tests/test_a.py …]

For every test file: its record of the last green run (what it used) is held against the working tree. Nothing it used
differs -> "kept". Anything else, no record, or a test that asks git -> it runs, alone in a process of its own, with a new
record. Red -> its record is thrown away. ``--plan`` runs nothing. ``--all`` = the nightly run: every test, new records.
The likeliest to fail go first: red last time, then the tests whose own file changed, then the most changed pieces.
"""
import argparse
import glob
import hashlib
import json
import os
import pickle
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collect  # noqa: E402
import each  # noqa: E402
import pick  # noqa: E402
import prints  # noqa: E402
import rec  # noqa: E402

ROOT = each.ROOT
VERSION = 2                                            # raise it when rec / prints / pick change their meaning


def tree(root, cache):
    """The working tree as it is (tracked and new files, not ignored ones) as a pick.State."""
    out = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=root, capture_output=True, check=True)
    files, texts = {}, {}
    for p in out.stdout.decode().split("\0"):
        q = os.path.join(root, p)
        if not p or p.startswith(("tasks/", "docs/img/")) or not os.path.isfile(q):
            continue
        with open(q, "rb") as fh:
            b = fh.read()
        if p in pick.VERSION_FILES:
            b = pick._VER.sub(rb'\1"', b)
        files[p] = hashlib.blake2b(b, digest_size=12).hexdigest()
        if p.endswith(".py"):
            texts[files[p]] = b

    def of(c):
        if c not in cache:
            if c not in texts:
                return None
            try:
                cache[c] = prints.pieces(texts[c].decode())
            except (SyntaxError, UnicodeDecodeError, ValueError):
                cache[c] = ({"*": c}, {}, {"*": set()})
        return cache[c]
    return pick.State(files, of)


def env_key():
    """What is outside the repository: the machine's Python, packages and Blender."""
    from importlib import metadata
    return pick.h(sys.version, *sorted(f"{d.metadata['Name']}={d.version}" for d in metadata.distributions()))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("-n", type=int, default=4)
    ap.add_argument("--level", default="names", choices=("file", "strict", "names", "lists"))
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args(argv)
    t0 = time.time()
    os.makedirs(a.store, exist_ok=True)
    f_store, f_pieces = os.path.join(a.store, "green.pkl"), os.path.join(a.store, "pieces.pkl")

    def load(p, d):
        try:
            with open(p, "rb") as fh:
                return pickle.load(fh)
        except (OSError, EOFError, pickle.UnpicklingError):
            return d
    cache = load(f_pieces, {})
    store = load(f_store, {})
    if store.get("version") != (VERSION, env_key(), a.level):
        store = {"version": (VERSION, env_key(), a.level), "green": {}, "red": {}}
    now = tree(ROOT, cache)
    tests = a.files or sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "tests", "test_*.py")))
    keep, todo = [], []
    for t in tests:
        g = store["green"].get(t)
        why = "no green result yet" if g is None else ""
        if g is not None and g["dep"]["git"]:
            why = "it asks git"
        if not why:
            parts = {(f, p): x for f, p, x in pick.parts_used(g["dep"], g["words"], now, a.level)}
            diff = [k for k in parts.keys() | g["parts"].keys() if parts.get(k) != g["parts"].get(k)]
            if diff:
                diff.sort()
                why = f"{len(diff)} changed: " + ", ".join(f"{f}:{p}" for f, p in diff[:3])
        if a.all or why:
            todo.append((0 if t in store["red"] else 1 if t + ":" in why else 2, -len(why), t, why or "nightly"))
        else:
            keep.append(t)
    todo.sort()
    left = sum(store["green"][t]["cpu"] for t in keep)
    print(f"KEPT {len(keep)} tests ({left / 60:.1f} processor-minutes); RUN {len(todo)}; decided in {time.time() - t0:.1f} s",
          flush=True)
    for _a, _b, t, why in todo:
        print(f"  run {t}: {why}", flush=True)
    bad = []
    if not a.plan and todo:
        rec.install_pth(sysconfig.get_paths()["purelib"])
        out = tempfile.mkdtemp(prefix="frdeps_")

        def go(t):
            d = os.path.join(out, t.replace("/", "_"))
            os.makedirs(d)
            return (*each.one(t, [], d), d)
        with ThreadPoolExecutor(a.n) as ex:
            for t, code, secs, text, _root, cpu, d in ex.map(go, [x[2] for x in todo]):
                print(f"{'ok ' if code in (0, 5) else 'RED'} {t} {secs:.1f} s, {cpu:.1f} s processor", flush=True)
                store["green"].pop(t, None)
                if code not in (0, 5):
                    bad.append(t)
                    store["red"][t] = time.time()
                    print(text[-3000:], flush=True)
                    continue
                store["red"].pop(t, None)
                r = {"F": {}, "O": set(), "L": set(), "X": set(), "D": set(), "E": set(), "G": 0}
                for x in collect.pack(d).values():
                    r = collect.merge({"t": r}, {"t": x})["t"]
                dep = pick.clean(r, now)
                words = pick.words_of(dep, now)
                store["green"][t] = {"dep": dep, "words": words, "cpu": cpu, "at": time.time(),
                                     "parts": {(f, p): x for f, p, x in pick.parts_used(dep, words, now, a.level)}}
        shutil.rmtree(out, ignore_errors=True)
    for p, d in ((f_store, store), (f_pieces, cache)):
        with open(p + ".new", "wb") as fh:
            pickle.dump(d, fh)
        os.replace(p + ".new", p)
    print(json.dumps({"kept": len(keep), "ran": len(todo), "red": bad, "seconds": round(time.time() - t0, 1)}))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
