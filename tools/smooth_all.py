"""The check for smooth surfaces (``tools/smooth_check.py``) over everything there is: every vehicle, machine, boat and ship, and each of their choices (task 0910).

    ~/venv/bin/python tools/smooth_all.py                                       every design as it comes, each choice once
    ~/venv/bin/python tools/smooth_all.py --designs "van_*,truck_site" --vary body,crane --level near
    ~/venv/bin/python tools/smooth_all.py --tree <folder of another branch> --out <file.json>

A piece that many vehicles share is made and looked at once (``--keep <folder>`` keeps that between runs). The list names the piece and the first
vehicle it was seen on; what is behind other pieces there is left out, as in the check itself. ``--pictures <folder> --worst 10`` draws the worst places,
close, under striped lights and as a map."""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import importlib
import json
import multiprocessing
import os
import pickle
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

NO_SHAPE = ("paint", "dirt", "plate", "state", "design", "permit", "wear", "wheels")      # turned wheels are the same wheels


def groups():
    """The packages that give vehicles and boats in this tree."""
    out = []
    for n in ("vehicles", "boats"):
        try:
            out.append(importlib.import_module("fresing_render.core." + n))
        except ModuleNotFoundError as e:
            if n not in str(e):
                raise
    return out


def cases(designs="*", vary="*", offered=False):
    """[(package, words, spec)]: each design as it comes, then with every choice of each field once; what a body or crane brings of its own is varied with it."""
    want = lambda n, t: any(fnmatch.fnmatch(n, q) for q in t.split(",") if q)                    # noqa: E731
    out, seen = [], set()
    for M in groups():
        def add(words, sp):
            key = json.dumps({k: v for k, v in sp.items() if k not in ("seed", "plate", "paint")}, sort_keys=True, default=str)
            if key not in seen:
                seen.add(key)
                out.append((M.__name__, words, sp))

        def around(d, sp, words, only=None, had=()):
            for f in M.fields(sp):
                if not getattr(f, "shape", True) or f.id in NO_SHAPE or f.id in had or f.sort == "number" or not want(f.id, vary) or only and not f.id.startswith(only):
                    continue
                now = M.value(sp, f.id) if hasattr(M, "value") else sp.get(f.id)
                for o in M.options(sp, f.id):
                    if o.id == now:
                        continue
                    try:
                        q = M.change(sp, **{f.id: o.id if f.sort == "one" else [o.id]})
                    except ValueError:
                        continue
                    if q.get(f.id) != (o.id if f.sort == "one" else [o.id]):
                        continue
                    add(f"{words} {f.id}={o.id}", q)
                    if only is None and f.sort == "one":
                        around(d, q, f"{words} {f.id}={o.id}", f.id + "_", [g.id for g in M.fields(sp)])
        for k in M.kinds():
            for d in M.designs_of(getattr(k, "id", k), offered):
                if want(d.id, designs):
                    sp = M.new(d.kind, design=d.id, seed=3)
                    sp = {**sp, "dirt": 0.0} if "dirt" in sp else sp
                    add(d.id, sp)
                    around(d, sp, d.id)
        try:                                                            # machines: the well-known ones to begin with, and what is drawn on its own
            frame, kit = (importlib.import_module(f"{M.__name__}.{n}") for n in ("machine_frame", "machine_kit"))
        except ModuleNotFoundError:
            continue
        for i, (_label, sp) in (frame.starts() if hasattr(frame, "starts") else {}).items():
            if want(sp["design"], designs) and want("start", vary):
                add(f"{sp['design']} start={i}", sp)
        out += [(kit.__name__, i, {"look": i}) for i in kit.looks() if want(i, designs)]
    return out


def parts_of(pack, sp, level):
    M = importlib.import_module(pack)
    return [p for p in (M.machine(sp["look"], level) if "look" in sp else M.design_of(sp).make(sp, level)).parts if len(p.T)]


def _code():
    """Changes with every change of the drawing code: what was kept from before is not used then."""
    h = hashlib.sha256()
    for M in groups():
        here = os.path.dirname(M.__file__)
        for d, _dirs, files in sorted(os.walk(here)):
            for f in sorted(q for q in files if q.endswith(".py")):
                with open(os.path.join(d, f), "rb") as q:
                    h.update(q.read())
    return h.hexdigest()[:12]


HUGE = 20.0                  # square metres: a larger piece (a ship's side, a deck) is not cut every 20 mm; only its shine is looked at


def _keep(modules, folder):
    """Shared shapes are made once: ``model_of`` of the frames answers from the disk."""
    code = _code()
    for n in modules:
        try:
            m = importlib.import_module("fresing_render.core." + n)
        except ModuleNotFoundError:
            continue
        make = m.model_of

        def kept(p, level, *more, _make=make):
            says = [q for q in more if not isinstance(q, dict)]
            f = os.path.join(folder, "m_" + hashlib.sha256(f"{code}|{level}|{says}|{p.key}".encode()).hexdigest()[:20])
            if os.path.exists(f):
                with open(f, "rb") as h:
                    return pickle.load(h)
            got = _make(p, level, *more)
            try:
                got.skin = None if hasattr(got, "skin") else None
                _write(f, pickle.dumps(got))
            except Exception:                                    # something in it that cannot be kept: made again next time
                pass
            return got
        m.model_of = kept


def _write(path, data):
    with open(f"{path}.{os.getpid()}", "wb") as h:
        h.write(data)
    os.replace(f"{path}.{os.getpid()}", path)


def same(p):
    """A name for a piece's shape that stays when it is moved, turned or mirrored."""
    P = np.asarray(p.V)[np.asarray(p.T, int)]
    M = np.asarray(p.N)[np.asarray(p.T, int)]
    e = np.sort(np.linalg.norm(P - np.roll(P, 1, 1), axis=2).ravel())
    d = np.sort(np.einsum("tij,tij->ti", M, np.roll(M, 1, 1)).ravel())
    return hashlib.sha256(np.round(np.concatenate([e * 2000, d * 100])).astype(np.int32).tobytes() + p.name.encode() + p.mat.encode()).hexdigest()[:20]


def _one(job):
    pack, words, sp, level, folder, only = job
    import smooth_check as C
    t = time.time()
    try:
        parts = parts_of(pack, sp, level)
    except Exception:
        return words, level, 0, [], {}, traceback.format_exc()[-600:], []
    faults, left, keys = [], {}, []
    for i, p in enumerate(parts):
        if only and only not in p.name:
            continue
        r = C.why(p)
        if r:
            left[p.name] = r
            continue
        k = same(p)
        keys.append(k)
        f = os.path.join(folder, "f_" + k)
        if os.path.exists(f):
            with open(f) as h:
                got = json.load(h)
        else:
            got = [[q.kind, int(np.argmin(np.linalg.norm(p.V - np.array(q.at), axis=1))), q.size, q.much, q.count] for q in C.look(p, cuts=C.area(p) < HUGE)]
            _write(f, json.dumps(got).encode())
        faults += [(k, C.Fault(kind, p.name, tuple(np.round(p.V[n], 4).tolist()), size, much, count, i)) for kind, n, size, much, count in got]
    hid = C._hidden(parts, [f for _k, f in faults])
    rows = [dict(piece=f.piece, mat=parts[f.index].mat, kind=f.kind, much=round(float(f.much), 2), score=round(float(f.score), 3), size=round(float(f.size), 3), at=[float(q) for q in f.at], shape=k, index=f.index)
            for (k, f), h in zip(faults, hid) if not h]
    return words, level, time.time() - t, rows, left, "", keys


def run(tree=ROOT, designs="*", vary="*", levels=("close", "near"), folder="", offered=False, only="", jobs=4, say=print):
    """-> (rows worst first: one per shape and place, how many vehicles looked at, how many shapes, [what could not be made])."""
    import tempfile
    sys.path.insert(0, tree)
    import bpy  # noqa: F401 - brings mathutils
    folder = folder or tempfile.mkdtemp(prefix="smooth_")
    os.makedirs(folder, exist_ok=True)
    todo = cases(designs, vary, offered)
    _keep(("vehicles.modular", "boats.ship_frame"), folder)
    todo = [(*c, level, folder, only) for level in levels for c in todo]
    rows, seen, shapes, failed, left = [], {}, set(), [], {}
    with multiprocessing.get_context("fork").Pool(jobs) as pool:
        for n, (words, level, took, got, out, wrong, keys) in enumerate(pool.imap(_one, todo, chunksize=1)):
            shapes.update(keys)
            left.update(out)
            if wrong:
                failed.append((words, level, wrong))
            new = {}
            for r in got:
                new.setdefault(r["shape"], []).append(r)
            for k, rs in new.items():
                if k not in seen:                                # the vehicle it is seen on first, there with every place one can see
                    seen[k] = words
                    rows += [{**r, "on": words, "level": level} for r in rs]
            if n % 20 == 19:
                say(f"{n + 1} of {len(todo)} … {len(shapes)} shapes, {len(rows)} places", flush=True)
    return sorted(rows, key=lambda r: -r["score"]), len(todo), len(shapes), failed, left


def draw(rows, table, folder, worst=10):
    """The worst places, one of each piece, close: under striped lights, and as a map of how the light bends (``smooth_check.pictures``)."""
    import smooth_check as C
    pick, by = [], {}
    for r in rows:
        if len(pick) < worst and r["piece"] not in [q["piece"] for q in pick]:
            pick.append(r)
            by.setdefault((r["on"], r["level"]), []).append(r)
    for (on, level), rs in by.items():
        parts = parts_of(*table[on], level)
        faults = [C.Fault(r["kind"], r["piece"], tuple(r["at"]), r["size"], r["much"], 9, r["index"]) for r in rows if (r["on"], r["level"]) == (on, level)]
        close = []
        for r in rs:
            p = parts[r["index"]]
            j = int(np.argmin(np.linalg.norm(p.V - np.array(r["at"]), axis=1)))
            to = p.N[np.linalg.norm(p.V - p.V[j], axis=1) < .05].sum(0)
            to /= np.linalg.norm(to) + 1e-9
            to = to + [.15 * np.sign(to[0] or 1), .15 * np.sign(to[1] or 1), .35]
            close.append((f"{pick.index(r):02d}_{r['piece'].replace(' ', '_').replace('/', '_')}_{level}", np.array(r["at"]), to / np.linalg.norm(to), max(.35, 3 * r["size"])))
        C.pictures(parts, faults, folder, views=[], close=close, width=440, samples=8)
    return pick


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tree", default=ROOT, help="the folder of the branch to look at")
    p.add_argument("--designs", default="*")
    p.add_argument("--vary", default="*", help="the choices to go through; - = none")
    p.add_argument("--level", default="close,near")
    p.add_argument("--only", default="", help="pieces with this word in their name")
    p.add_argument("--offered", action="store_true", help="only what a user can choose today")
    p.add_argument("--keep", default="", help="a folder for what was made")
    p.add_argument("--out", default="")
    p.add_argument("--jobs", type=int, default=4, help="processes side by side; a big ship takes 2 GB each")
    p.add_argument("--most", type=int, default=20)
    p.add_argument("--pictures", default="", help="a folder for pictures of the worst places")
    p.add_argument("--worst", type=int, default=10)
    a = p.parse_args(argv)
    t = time.time()
    rows, n, shapes, failed, left = run(a.tree, a.designs, a.vary, a.level.split(","), a.keep, a.offered, a.only, a.jobs)
    print(f"{n} vehicles, {shapes} shapes, {len(rows)} places not smooth, {time.time() - t:.0f} s; {len(failed)} could not be made")
    for r in rows[:a.most]:
        print(f"{r['kind']:6}{r['much']:7.1f}  {1000 * r['size']:5.0f} mm  {r['piece']:26} {r['at']}  {r['on']} ({r['level']})")
    for w, l, e in failed[:5]:
        print("NOT MADE", w, l, e.strip().splitlines()[-1])
    if a.out:
        with open(a.out, "w") as f:
            json.dump(dict(rows=rows, vehicles=n, shapes=shapes, failed=failed, left=left), f)
    if a.pictures:
        draw(rows, {words: (pack, sp) for pack, words, sp in cases(a.designs, a.vary, a.offered)}, a.pictures, a.worst)
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
