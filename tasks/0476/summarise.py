"""Study 0476: the measure_*.json files of drive.py as one table (markdown).

    python3 tasks/0476/summarise.py tasks/0476/results/measure_*.json
"""
import json
import sys

for path in sys.argv[1:]:
    R = json.load(open(path))
    print(f"\n### {R['parts']:,} parts, {R['objects']:,} objects ({path.split('/')[-1]})\n")
    g = R["group_parts"]
    print(f"Getting a group's parts: today `logic.parts_in_group` {g['parts_in_group_huge_s'] * 1000:.0f} ms (largest), "
          f"{g['parts_in_group_middle_s'] * 1000:.0f} ms (middle); an index of every group made once "
          f"{g['index_once_s'] * 1000:.0f} ms. A held part moved: next redraw {R.get('moved_part_redraw_s', 0) * 1000:.0f} ms.\n")
    print("| Case | Look | Parts | Triangles / lines | Show (ms) | Our draw per redraw (ms) | View redraw before → with (ms) | Memory (MB) |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for cid, looks in R["cases"].items():
        for look, r in looks.items():
            tl = f"{r['tris']:,}" + (f" / {r['lines']:,}" if r.get("lines") else "")
            if r.get("fallback"):
                tl += f" ({r['fallback']})"
            print(f"| {cid} | {look} | {r['parts']:,} | {tl} | {r['show_s'] * 1000:.0f} | {r['handler_s'] * 1000:.1f} | "
                  f"{r.get('base_redraw_s', 0) * 1000:.0f} → {r['redraw_s'] * 1000:.0f} | {r['rss_mb']} |")
