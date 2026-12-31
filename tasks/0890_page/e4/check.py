"""Check the model at each station of both sequences, including the review shots."""

import sys
from pathlib import Path

import bpy  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from fresing_render.core import boats as B
from fresing_render.core import build_check
from fresing_render.core.boats import backhoe
from fresing_render.core.boats import ship_frame as F


def cases():
    for length, *_ in backhoe.SIZES:
        for t in sorted({s[0] for s in backhoe.SCOOP} | {9, 14, 15, 19.7, 25.5}):
            fill = 67 if length == 72 and t == 19.7 else 35 if length == 48 and t == 12 else 0
            yield {"length": length, "hull_mode": "dig", "hull_scoop": t, "hull_fill": fill}
        for direction in ("ahead", "astern"):
            for t in sorted(set(backhoe.STEP) | {48, 90, 165, 260, 290, 320, 336}):
                yield {"length": length, "hull_mode": direction, "hull_step": t}


def main():
    bad = 0
    for i, own in enumerate(cases(), 1):
        sp = B.new("offshore", design="backhoe_dredger", **own)
        lay = B.design(sp["design"]).frame.layout(sp)
        p = lay.form.plan
        model = F.joined(lay, "near", units=True)
        rows = build_check.check(model, "near", ground=p.bed - p.water)
        print(i, own, len(lay.clashes), len(rows), flush=True)
        for item in (*lay.clashes, *rows):
            print(item, flush=True)
            bad += 1
    if bad:
        raise SystemExit(f"{bad} findings")


if __name__ == "__main__":
    main()
