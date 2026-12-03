"""Task 0481: the timing table (markdown) from the logs of shots481.py runs (lines "[P481] time {...}").

    python3 tasks/0481/times481.py <label>=<log> ...      (e.g. "crane 2560=~/p481.log")

Each value: the mean of the runs' rounds (2 rounds of 20 redraws each).
"""
import json
import sys
from collections import defaultdict


def rows(path):
    for line in open(path, errors="replace"):
        if line.startswith("[P481] time "):
            yield json.loads(line[len("[P481] time "):])


def table(runs):
    out = ["| Model · screen | Look | Open | Side panel: redraw ms | of it the overlay ms | Left panel: redraw ms "
           "| of it the overlay ms |", "| --- | --- | --- | --- | --- | --- | --- |"]
    extra = []
    for label, path in runs:
        acc = defaultdict(list)
        for r in rows(path):
            if "window_ms" in r:
                extra.append(f"| {label} | {r['case']} | whole window {r['window_ms']} ms | both overlays "
                             f"{r['overlays_ms']} ms |")
                continue
            acc[(r["case"], r["open"])].append(r)
        for (case, k), rs in acc.items():
            def m(key):
                v = [r[key] for r in rs if key in r]
                return f"{sum(v) / len(v):.1f}" if v else "–"
            if case.startswith("new + lesson"):
                extra.append(f"| {label} | {case} | side panel {m('ui_ms')} ms | look + lesson {m('ui_overlay_ms')} ms"
                             f" + the highlight's own {m('highlight_own_ms')} ms |")
                continue
            ov = m("ui_overlay_ms") if case.startswith("new") else "–"
            tov = m("tools_overlay_ms") if case == "new, left same" else "–"
            out.append(f"| {label} | {case} | {k} | {m('ui_ms')} | {ov} | {m('tools_ms')} | {tov} |")
    return "\n".join(out) + "\n\n| Model · screen | Case | | |\n| --- | --- | --- | --- |\n" + "\n".join(extra)


if __name__ == "__main__":
    print(table([a.split("=", 1) for a in sys.argv[1:]]))
