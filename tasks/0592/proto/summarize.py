"""Task 0592: the prototype's numbers as Markdown tables (from out/*.json), for the report; also writes
``tasks/0592/results.json``.  ~/venv/bin/python summarize.py"""
from __future__ import annotations

import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def load(name):
    p = os.path.join(OUT, name + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


def main():
    allres = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(os.path.join(OUT, "*.json"))}
    json.dump(allres, open(os.path.join(HERE, "..", "results.json"), "w"), indent=1, sort_keys=True)
    print("| Way | Products (on screen at once) | Make (s) | Frame median / 95 % (ms) | of which products (ms) | "
          "Memory for the products (MB) | Saved file + (MB) | Drawn where the logic says |")
    print("|---|---|---|---|---|---|---|---|")
    base = load("none_200")
    for m, label in (("gn", "Geometry Nodes table"), ("handler", "Frame handler + points"),
                     ("keys", "Keyed objects (thinned)"), ("dense", "Keyed objects (every frame)")):
        for n in (200, 2000, 10000):
            d = load(f"{m}_{n}")
            if not d:
                continue
            own = d["play_ms_median"] - d.get("machine_only_ms_median", 0.0)
            saved = f"{d['blend_mb'] - base['blend_mb']:+.1f}" if "blend_mb" in d and base else "–"
            place = f"{d['worst_place_mm']:.2f} mm" if "worst_place_mm" in d else "–"
            print(f"| {label} | {n:,} ({d['on_line_max']:,}) | {d['make_s']:.2f} | {d['play_ms_median']:.2f} / "
                  f"{d['play_ms_p95']:.2f} | {own:.2f} | {d['rss_products_mb']:.0f} | {saved} | {place} |")
    if base:
        print(f"\nMachine alone (no products): {base['play_ms_median']:.2f} ms a frame; import {base['import_s']:.1f} s; "
              f"logic for 200 cartons {base['logic_s']:.1f} s; saved file {base['blend_mb']:.1f} MB")
    print()
    print("| Physics run | Frames | Run (s) | Frame median / 95 % / max (ms) | Tipped on B | Off B early | Passed the end "
          "| Out of order | End vs the logic's pick (s) median [min, max] | Turned (upright) 95 % / max | "
          "Sideways max (mm) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for tag, label in (("rigid_a", "stopper + gate, 10 substeps"), ("rigid_b", "the same again"),
                       ("rigid_s20", "stopper + gate, 20 substeps"), ("rigid_free", "no stopper, no gate")):
        d = load(tag)
        if not d:
            continue
        print(f"| {label} | {d['frames']:,} | {d['total_s']:.0f} | {d['frame_ms_median']:.1f} / {d['frame_ms_p95']:.1f} / "
              f"{d['frame_ms_max']:.0f} | {d['tipped_on_b']} | {d['fell_off_the_side']} | {d['passed_the_end']} | "
              f"{d['passed_out_of_order']} | {d['end_vs_logic_pick_s_median']:+.2f} [{d['end_vs_logic_pick_s_min']:+.2f}, "
              f"{d['end_vs_logic_pick_s_max']:+.2f}] | {d['turned_on_b_deg_p95']:.1f}° / {d['turned_on_b_deg_max']:.1f}° | "
              f"{d['sideways_on_b_mm_max']:.0f} |")


if __name__ == "__main__":
    main()
