"""Task 0596: the shot rules over 200 invented projects – do they keep the rules, are two projects' shots different,
does "more like this" move the next proposals. Pure Python, no Blender, no model.

usage: ~/venv/bin/python bench_shots.py [--out ../results/shots.json]
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import shot_rules as S  # noqa: E402

PAINTS = ["#13447C", "#F9A800", "#CBD0CC", "#2874B2", "#E75B12", "#373F43", "#C1121C", "#48A43F", "#0A0A0D",
          "#A5A8A6"]
WORDS = ["crane", "winch", "gantry", "router", "press", "conveyor", "skid", "mill", "lift", "robot cell"]


def projects(n=200, seed=596):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        use = rng.choice(S.USES)
        shape = rng.choice(("tall", "long", "compact"))
        base = rng.uniform(0.6, 12.0)
        size = {"tall": (base * 0.4, base * 0.5, base), "long": (base, base * 0.6, base * 0.3),
                "compact": (base * 0.8, base * 0.7, base * 0.7)}[shape]
        out.append(S.Model(size=size, use=use, paint=rng.choice(PAINTS),
                           project=f"{rng.choice(WORDS)} {i} / parts {rng.random():.6f}"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "..", "results", "shots.json"))
    a = ap.parse_args()
    ms = projects()
    props = [S.propose(m) for m in ms]
    broken = [(i, s.name, b) for i, (m, ps) in enumerate(zip(ms, props)) for s in ps for b in S.check(s, m)]
    heroes = [ps[0].key() for ps in props]
    same_pairs = sum(1 for x, y in itertools.combinations(heroes, 2) if x == y)
    pairs = len(heroes) * (len(heroes) - 1) // 2
    # the same project twice: the same proposals (a project keeps its own look between sessions)
    again = sum(1 for m, ps in zip(ms, props) if [s.key() for s in S.propose(m)] == [s.key() for s in ps])
    # "show me others": round 1 differs from round 0 for the same project
    other = sum(1 for m, ps in zip(ms, props) if S.propose(m, round_=1)[0].key() != ps[0].key())
    # two lookalike machines (same size, use and paint, other project names): how often the same hero
    twin_same = 0
    for i in range(100):
        m1 = S.Model(size=(6, 3, 8), use="lifting", paint="#F9A800", project=f"crane A{i}")
        m2 = S.Model(size=(6, 3, 8), use="lifting", paint="#F9A800", project=f"crane B{i}")
        twin_same += S.propose(m1)[0].key() == S.propose(m2)[0].key()
    # taste: a user who likes low, dark, studio shots three times – where do the next ten heroes land?
    m = S.Model(size=(2.0, 1.5, 1.6), use="product", paint="#2874B2", project="taste test")
    t = S.Taste()
    before = [S.propose(m, round_=r)[0] for r in range(40)]
    for r in range(3):
        sh = S.Shot("liked", 300.0, 0.9, -5, 55, 0.8, "DARK", 200, 35, "COLOR", "#202428", "NONE")
        t.more(sh, m)
    after = [S.propose(m, t, round_=r)[0] for r in range(40)]
    res = {
        "projects": len(ms), "proposals": sum(len(p) for p in props),
        "rule_breaks": len(broken), "rule_break_examples": broken[:5],
        "hero_pairs_alike": same_pairs, "hero_pairs": pairs, "hero_alike_pct": round(100 * same_pairs / pairs, 2),
        "distinct_heroes": len(set(heroes)),
        "same_project_same_proposals": again, "show_me_others_changes_hero": other,
        "twins_same_hero_of_100": twin_same,
        "taste_dark_share_before": sum(s.light == "DARK" for s in before) / 40,
        "taste_dark_share_after": sum(s.light == "DARK" for s in after) / 40,
        "taste_height_mean_before": round(statistics.mean(s.height_share for s in before), 3),
        "taste_height_mean_after": round(statistics.mean(s.height_share for s in after), 3),
        "taste_lens_mean_before": round(statistics.mean(s.lens for s in before), 1),
        "taste_lens_mean_after": round(statistics.mean(s.lens for s in after), 1),
        "lights": {k: sum(1 for ps in props if ps[0].light == k) for k in ("PRODUCT", "DARK", "STUDIO", "WHITE",
                                                                             "SUN", "OVERCAST")},
        "places": {k: sum(1 for ps in props if ps[0].place == k) for k in
                   ("COLOR", "QUAY", "SKY", "DECK", "SEA", "FACTORY", "ASSEMBLY", "CNC")},
        "pacing_examples": {"boom 30° on a 5 m boom (far end 2.6 m)": S.motion_seconds(2.6, 5.0),
                            "trolley 1.5 m": S.motion_seconds(1.5, 1.2),
                            "gripper 60 mm": S.motion_seconds(0.06, 0.2),
                            "orbit 60°, slow": S.orbit_seconds(60, 6, slow=True),
                            "orbit 360°": S.orbit_seconds(360, 6)},
    }
    print(json.dumps(res, indent=1))
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
