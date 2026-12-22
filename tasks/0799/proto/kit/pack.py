"""Kit of study 0799: results.txt (a table) and fresing_landscape_results.zip from the cases' .json files."""
import glob
import json
import os
import sys
import zipfile

OUT = sys.argv[sys.argv.index("--") + 1]
L = []
for p in sorted(glob.glob(os.path.join(OUT, "*m_*k.json"))):
    with open(p, encoding="utf-8") as fh:
        d = json.load(fh)
    L += ["", f"{d['site_m']:g} m site, {d.get('plants', 0):,} plants, {d.get('parts', 0):,} parts  |  {d.get('renderer', '?')}  |  "
          f"view {d.get('view_px')}  |  whole case {d.get('whole_case_s')} s"]
    for way, v in d["ways"].items():
        t = f"  {way:10s}"
        for eye in ("stand", "high", "material_preview"):
            if eye in v:
                t += f"  {eye}: {v[eye]['ms']:8.1f} ms = {v[eye]['per_s']:7.2f} pictures/s"
                if "step_ms" in v[eye]:
                    t += f" (step {v[eye]['step_ms']:.0f} ms)"
        L.append(t + f"  memory {v.get('ram_mb', '?')} MB")
    L += [f"  {k}: {d[k]}" for k in ("stopped_early", "error") if k in d]
text = "Fresing Render - study 0799, big landscapes\n" + "\n".join(L) + "\n"
print(text)
with open(os.path.join(OUT, "results.txt"), "w", encoding="utf-8") as fh:
    fh.write(text)
with zipfile.ZipFile(os.path.join(OUT, "fresing_landscape_results.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for p in glob.glob(os.path.join(OUT, "*m_*k*.*")) + [os.path.join(OUT, "results.txt")]:
        if p.endswith((".json", ".png", ".txt")):
            z.write(p, os.path.basename(p))
