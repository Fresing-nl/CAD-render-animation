"""Task 0788 (prototype): the recorder's process files -> one packed text per job, printed in the log and read back.

    collect.pack(folder)       {test: {"F": {file: [lines]}, "O": [...], "L": [...], "X": [...], "G": 1}}
    collect.show(folder)       prints it as lines "FRDEPS <n>/<of> <base85 of lzma>"
    collect.read(text)         the same dict from a job's log
"""
import base64
import glob
import json
import lzma
import os
import re


def pack(folder):
    out = {}
    for p in glob.glob(os.path.join(folder, "*.txt")):
        cur = "-"
        with open(p, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                k, _, v = ln.rstrip("\n").partition(" ")
                if k == "T":
                    cur = v
                    continue
                t = out.setdefault(cur, {"F": {}, "O": set(), "L": set(), "X": set(), "D": set(), "E": set(), "S": set(), "G": 0})
                if k == "F":
                    f, _, n = v.rpartition(":")
                    t["F"].setdefault(f, set()).add(int(n))
                elif k == "G":
                    t["G"] = 1
                elif k in t:
                    t[k].add(v)
    return out


def merge(a, b):
    for t, d in b.items():
        x = a.setdefault(t, {"F": {}, "O": set(), "L": set(), "X": set(), "D": set(), "E": set(), "S": set(), "G": 0})
        for f, ls in d["F"].items():
            x["F"].setdefault(f, set()).update(ls)
        for k in "OLXDES":
            x[k].update(d[k])
        x["G"] |= d["G"]
    return a


def _small(d):
    files = sorted({f for t in d.values() for f in t["F"]})
    no = {f: i for i, f in enumerate(files)}

    def deltas(ls):
        ls, out, last = sorted(ls), [], 0
        for n in ls:
            out.append(n - last)
            last = n
        return out
    return {"files": files, "tests": {t: {"F": [[no[f]] + deltas(x["F"][f]) for f in sorted(x["F"])], "O": sorted(x["O"]),
                                         "L": sorted(x["L"]), "X": sorted(x["X"]), "D": sorted(x["D"]), "E": sorted(x["E"]), "S": sorted(x.get("S", ())),
                                         "G": x["G"]} for t, x in d.items()}}


def dumps(d):
    return base64.b85encode(lzma.compress(json.dumps(_small(d), separators=(",", ":")).encode(), preset=6)).decode()


def loads(s):
    j = json.loads(lzma.decompress(base64.b85decode(s)))
    out = {}
    for t, x in j["tests"].items():
        F = {}
        for row in x["F"]:
            n, ls = 0, set()
            for dlt in row[1:]:
                n += dlt
                ls.add(n)
            F[j["files"][row[0]]] = ls
        out[t] = {"F": F, "O": set(x["O"]), "L": set(x["L"]), "X": set(x["X"]), "D": set(x.get("D", ())),
                  "E": set(x.get("E", ())), "S": set(x.get("S", ())), "G": x["G"]}
    return out


def show(folder):
    s = dumps(pack(folder))
    n = 6000
    parts = [s[i:i + n] for i in range(0, len(s), n)]
    print()
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            print("FRCPU " + next(ln.split(":", 1)[1].strip() for ln in fh if ln.startswith("model name")))
    except (OSError, StopIteration):
        pass
    for i, p in enumerate(parts, 1):
        print(f"FRDEPS {i}/{len(parts)} {p}", flush=True)


def read(text):
    got, out = {}, {}
    for m in re.finditer(r"FRDEPS (\d+)/(\d+) (\S+)", text):
        i, k = int(m[1]), int(m[2])
        got[i] = m[3]
        if i == k:
            merge(out, loads("".join(got[j] for j in range(1, k + 1))))
            got = {}
    return out
