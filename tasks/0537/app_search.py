"""Task 0537, route C: one search inside the app over functions, guide sections and lessons (no Blender).

    ~/venv/bin/python tasks/0537/app_search.py <index.json> "turntabel" ["drag chain" ...]
    ~/venv/bin/python tasks/0537/app_search.py <index.json> --test tasks/0537/queries.json

A real build would put this in fresing_render/core/search.py; the side panel draws its results the way Settings > Keys
draws its own (a text field with TEXTEDIT_UPDATE + rows), and each row offers what fits: **Go there** (opens the panel,
panels.open_to), **Show me** (the lesson step / test-tour stop) and **Guide** (learning.open_guide(anchor)).

Index: the function list (title, family, where in the side panel, its guide anchor, lesson, tour), the guide's sections
(index.json from build_proto.py – shipped with the guide at release) and the lessons' steps. Matching: each typed word
(stop words left out) must match a word of the entry – whole, as its start (3+ letters), or with one letter wrong (5+
letters); the title counts 4 x, the function's other names 3 x, the text 1 x per hit (capped).
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))

STOP = set("a an the of to in on my i how do does is are where what can it and or with for".split())


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower().replace("-", "")) if w not in STOP]


def near(a: str, b: str) -> bool:
    """One letter wrong, missing, extra or two letters swapped."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    s, l_ = (a, b) if len(a) < len(b) else (b, a)
    return any(l_[:i] + l_[i + 1:] == s for i in range(len(l_)))


def hit(q: str, vocab: list[str]) -> float:
    best = 0.0
    for w in vocab:
        if w == q:
            return 1.0
        if len(q) >= 3 and w.startswith(q):
            best = max(best, 0.8)
        elif len(q) >= 5 and near(q, w):
            best = max(best, 0.6)
    return best


class Index:
    def __init__(self, sections: list[dict]):
        from fresing_render.core import functions as F, places
        self.items = []
        for f in F.FUNCTIONS.values():
            try:
                where = places.where(f.panel, f.fold)
            except KeyError:
                where = f.panel
            self.items.append({"kind": "function", "id": f.id, "title": f.title, "where": where, "guide": f.guide,
                               "lesson": f.lesson, "tour": f.tour[0] if f.tour else "",
                               "t": words(f.title), "k": words(f.id + " " + F.FAMILIES.get(f.family, "")), "x": []})
        for s in sections:
            self.items.append({"kind": "guide", "id": s["id"], "title": s["t"], "where": s["p"], "guide": s["id"],
                               "t": words(s["t"]), "k": words(s.get("k", "")), "x": words(s["x"])})
        lessons = F.read_lessons(os.path.join(ROOT, "fresing_render", "blender", "lessons"))
        for lid, steps in lessons.items():
            for i, fid in enumerate(steps, 1):
                f = F.FUNCTIONS.get(fid)
                if f:
                    self.items.append({"kind": "lesson", "id": f"{lid}:{i}", "title": f"Lesson “{lid}”, step {i}: {f.title}",
                                       "where": "Learn > Show me", "guide": f.guide, "lesson": f"{lid}:{i}",
                                       "t": words(f.title), "k": [], "x": []})
        for it in self.items:
            it["xs"] = set(it["x"])

    def search(self, text: str, n: int = 10) -> list[dict]:
        qs = words(text)
        if not qs:
            return []
        out = []
        for it in self.items:
            score, ok = 0.0, True
            for q in qs:
                t, k = hit(q, it["t"]), hit(q, it["k"])
                x = 1.0 if q in it["xs"] else (hit(q, list(it["xs"])) if len(it["xs"]) < 4000 else 0)
                if not (t or k or x):
                    ok = False
                    break
                score += 4 * t + 3 * k + min(it["x"].count(q), 8) / 8 + x
            if ok:
                score += {"function": 0.6, "guide": 0.3, "lesson": 0.0}[it["kind"]]   # a function first: it can be opened
                out.append((score, it))
        # a function and its guide section are ONE row: the function (it can be opened), scored as the better of both
        by_anchor = {}
        for score, it in out:
            if it["kind"] == "guide":
                by_anchor[it["id"]] = max(by_anchor.get(it["id"], 0), score)
        has_fn = {it["guide"] for _s, it in out if it["kind"] == "function"}
        merged = []
        for score, it in out:
            if it["kind"] == "guide" and it["id"] in has_fn:
                continue
            if it["kind"] == "function":
                score = max(score, by_anchor.get(it["guide"], 0) + 0.6)
            merged.append((score, it))
        merged.sort(key=lambda p: -p[0])
        top = merged[0][0] if merged else 0
        res = [it for sc, it in merged[:n] if sc >= 0.3 * top]      # weak text-only hits stay out
        return res


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    import time
    t0 = time.perf_counter()
    idx = Index(json.load(open(argv[0], encoding="utf-8")))
    t_build = time.perf_counter() - t0
    if argv[1] == "--test":
        qs = json.load(open(argv[2], encoding="utf-8"))
        ranks, t_q = [], []
        for q, want in qs:
            t1 = time.perf_counter()
            r = idx.search(q)
            t_q.append(time.perf_counter() - t1)
            rank = next((i + 1 for i, it in enumerate(r) if it["guide"] in want), 0)
            ranks.append(rank)
            first = r[0] if r else {"kind": "-", "title": "nothing"}
            print(f"{q:26s} rank {rank or '-':>2}   first: {first['kind']:8s} {first['title'][:44]}")
        print(f"index: {len(idx.items)} entries, built in {t_build * 1000:.0f} ms; a search {max(t_q) * 1000:.0f} ms "
              f"at most; first {sum(r == 1 for r in ranks)}/{len(ranks)}, top 3 {sum(0 < r <= 3 for r in ranks)}, "
              f"top 5 {sum(0 < r <= 5 for r in ranks)}")
        return 0
    for q in argv[1:]:
        print(f"“{q}”")
        for it in idx.search(q, 6):
            acts = ["Go there"] if it["kind"] == "function" else []
            if it.get("lesson") or it.get("tour"):
                acts.append("Show me")
            if it["guide"]:
                acts.append("Guide")
            print(f"   {it['kind']:8s} {it['title'][:46]:46s} {it['where'][:40]:40s} [{' · '.join(acts)}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
