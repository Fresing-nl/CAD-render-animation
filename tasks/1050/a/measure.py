"""Rebuild the cost and inspection tables from run.py outputs. Pass the survey and repeat directories."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
PLACES = "village town port bridge mountain rail coast industrial polder suburb airport wood".split()
LABELS = dict(zip(PLACES, ("Village", "Town", "Harbour", "Bridge", "Mountain", "Rail yard", "Beach",
                           "Estate", "Polder", "Suburb", "Airport", "Wood")))


def read(folder, name, side, setting, series):
    stem = folder / f"{name}-{side}-{setting}"
    r = json.loads(stem.with_suffix(".json").read_text())
    a = json.loads(stem.with_suffix(".audit").read_text())
    costs = [(v, "Fit " + k) for k, v in r["times"]["work"].items()]
    costs += [(v, k.removeprefix("The ")) for k, v in r["times"]["put"].items()]
    slow = sorted(costs, reverse=True)
    label = LABELS[name]
    rows = a["counts"]
    warnings = " · ".join(f"{key} × {count}" for key, count in sorted(rows.items())) or "—"

    def count(code):
        return sum(n for k, n in rows.items() if k.startswith(code + "/"))

    seams = [s for s in a["seams"] if s[0] == "way" or s[1].endswith(("/drive", "/door", "/ramp", "/yard"))]
    levels = f"{min(s[2] for s in seams):+.2f} to {max(s[3] for s in seams):+.2f}" if seams else "—"
    return dict(series=series, place=label, km2=side**2, detail=setting, points=r["counts"]["points"],
               objects=r["objects"], make_s=round(r["make"], 2), peak_mib=round(r["mib"]),
               blend_bytes=r["bytes"], drone_s=round(r["drone"], 2), eye_s=round(r["eye"], 2),
               far_s=round(r["far"], 2), steps=r.get("frames", 100), steps_s=round(r["fps"], 2),
               slowest=slow[0][1], seconds=round(slow[0][0], 2), second=slow[1][1], second_s=round(slow[1][0], 2),
               solids=a["solids"], overlap=count("overlap"), floating=count("floating"), buried=count("buried"),
               parking_hits=sum(code == "street" and "/park/" in key for code, key, *_ in a["rows"]),
               warnings=warnings, way_drive_m=levels)


def tables(rows):
    with (HERE / "results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    lines = []
    for series, heading in (("scale", "One airfield, three sizes"), ("survey", "Twelve one-kilometre squares")):
        lines += ["## " + heading, "",
                  "| Place | km² | Details | Make s | Peak MiB | File MiB | Drone s | Steps/s | Two slowest timed stages in seconds |",
                  "|---|---:|---|---:|---:|---:|---:|---:|---|"]
        for r in rows:
            if r["series"] == series:
                lines.append(("| {place} | {km2} | {detail} | {make_s:.1f} | {peak_mib:,} | {size:.1f} | {drone_s:.1f} | "
                              "{steps_s:.2f} | {slowest} {seconds:.1f} · {second} {second_s:.1f} |").format(
                                  size=r["blend_bytes"]/2**20, **r))
        lines.append("")
    lines += ["## What the checker found", "", "All warning kinds are in the last column, including the three totals.",
              "", "| Series | Place | km² | Details | Solids | Overlap | In air | Buried | Path and drive range m | All flags by kind |",
              "|---|---|---:|---|---:|---:|---:|---:|---|---|"]
    for r in rows:
        lines.append(("| {series} | {place} | {km2} | {detail} | {solids:,} | {overlap} | {floating} | {buried} | "
                      "{way_drive_m} | {warnings} |").format(**r))
    p = HERE / "MEASURED.md"
    intro = p.read_text().split("## One airfield, three sizes")[0]
    p.write_text(intro.rstrip() + "\n\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    survey, repeat = map(Path, sys.argv[1:])
    cases = [(survey, n, 1, "survey") for n in PLACES] + [(repeat, "airport", k, "scale") for k in (1, 2, 5)]
    tables([read(folder, name, side, mode, series) for folder, name, side, series in cases
            for mode in ("defaults", "all")])
