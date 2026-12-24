"""0865b: random three-way merges of a task table (tools/task_list.py), judged by an own model cell by cell. Pure text."""
import sys, os, random, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4, "tools"))
import task_list as T, merge_train as M
words = lambda b, o, t: M.merge_words_of(b, o, t) if hasattr(M, "merge_words_of") else o
SEC = ["Open and running", "Waiting", "Done"]
def text(d): 
    out = ["# Tasks", ""]
    for s in SEC:
        out += [f"## {s}", "", "| # | Task | Status |" if s != "Done" else "| # | Task | Version |", "| --- | --- | --- |"] + [f"| {n} | {a} | {c} |" for n, a, c in d[s]] + [""]
    return "\n".join(out)
def read(t): return {s: {T.number(r): [c.strip() for c in T.cells(r)][1:] for r in t.rows.values()} for s, t in T.parse(t)[1].items()}
def base(r): 
    n = iter(range(100, 999)); return {s: [[f"0{next(n)}", f"text {r.random():.3f}", "open" if s != "Done" else f"0.2.{r.randint(1,99)}"] for _ in range(r.randint(2, 6))] for s in SEC}
def edit(d, r, tag):
    d = {s: [list(x) for x in v] for s, v in d.items()}
    for i in range(r.randint(1, 4)):
        s = r.choice(SEC); v = d[s]; k = r.random()
        if k < .25: v.insert(r.randint(0, len(v)), [f"1{tag}{i}{r.randint(0,9)}", f"new {tag}{r.random():.3f}", "open"])
        elif k < .55 and v: x = r.choice(v); x[r.choice([1, 2])] = f"{tag}{r.random():.3f}"
        elif k < .7 and v: v.pop(r.randrange(len(v)))
        elif v: x = v.pop(r.randrange(len(v))); q = r.choice([z for z in SEC if z != s]); d[q].insert(r.randint(0, len(d[q])), x)
    return d
bad = collections.Counter(); shown = {}
N = 20000
for seed in range(N):
    r = random.Random(seed); b = base(r); o, t = edit(b, r, "1"), edit(b, r, "2")
    B, O, H = text(b), text(o), text(t); cl = []
    try: m = T.merge(B, O, H, words, clashes=cl); los = T.lost(B, O, H, m)
    except Exception as e: bad["error " + repr(e)[:60]] += 1; shown.setdefault("error", seed); continue
    mb, mo, mt, mm = map(read, (B, O, H, m)); f = None
    nums = lambda d: {n: s for s, v in d.items() for n in v}
    nb, no, nt, nm = map(nums, (mb, mo, mt, mm))
    for n in set(no) | set(nt):
        both = n in no and n in nt
        if n not in nm and not (n in nb and (n not in no or n not in nt)): f = ("row gone", n)
        elif n not in nm and n in nb and (n in no and (no[n] != nb[n] or mo[no[n]][n] != mb[nb[n]][n]) or n in nt and (nt[n] != nb[n] or mt[nt[n]][n] != mb[nb[n]][n])): f = ("row changed by one, removed by other: gone", n)
        elif n in nm and both and n in nb:
            vb, vo, vt, vm = mb[nb[n]][n], mo[no[n]][n], mt[nt[n]][n], mm[nm[n]][n]
            for c in range(2):
                w = {vo[c], vt[c]} - {vb[c]} or {vb[c]}
                if vm[c] not in w: f = ("cell lost" + (" (row moved on one side)" if no[n] != nt[n] else ""), n)
        if f:
            key = f[0] + (" | stopped by lost()" if los else " | clash noted" if any(n in x for x in cl) else " | NOTHING SAID"); bad[key] += 1; shown.setdefault(key, (seed, n)); f = None
        if sum(n in v for v in mm.values()) > 1 and max(sum(n in v for v in d.values()) for d in (mo, mt)) < 2:
            key = "row twice" + (" | stopped by lost()" if los else " | NOTHING SAID"); bad[key] += 1; shown.setdefault(key, (seed, n))
print(N, "merges"); [print(f"{v:6} {k}   e.g. seed, number {shown.get(k)}") for k, v in bad.most_common()]
for k, v in shown.items():
    if "NOTHING" in k or "clash" in k:
        seed, n = v; r = random.Random(seed); b = base(r); o, t = edit(b, r, "1"), edit(b, r, "2"); m = T.merge(text(b), text(o), text(t), words)
        print("\n" + k); [print(f"  {w:6}", [(s, x) for s, d in read(z).items() for q, x in d.items() if q == n]) for w, z in (("base", text(b)), ("main", text(o)), ("task", text(t)), ("merged", m))]
