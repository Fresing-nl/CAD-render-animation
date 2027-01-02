"""One local page. No web resources, project paths or user names."""
from html import escape
import json
from pathlib import Path
import sys

LEVELS = ("NONE", "QUALITY", "BALANCED", "PERFORMANCE", "ULTRA_PERFORMANCE")
VERSIONS = ("5.2.3", "5.3.1")
BACKENDS = ("OPENGL", "VULKAN")


def cases(version, backend):
    yield "Plain"
    if backend == "OPENGL":
        yield "Live"
        if version == VERSIONS[1]:
            yield from LEVELS


def key(version, backend, mode):
    return f"{version}-{backend}-{mode}"


def rates(times, start):
    """Include the first scheduled draw and the change from turning to panning."""
    stamps = [start, *times["turn"], *times["pan"]]
    gap = max(b-a for a, b in zip(stamps, stamps[1:]))
    turn = len(times["turn"]) / (times["turn"][-1] - start)
    pan = len(times["pan"]) / (times["pan"][-1] - times["turn"][-1])
    return dict(turn=round(turn, 1), pan=round(pan, 1), gap_ms=round(1000*gap))


def clean_time(samples):
    """First reading within 2 grey steps of the last for >=1 s, with no gaps >0.6 s."""
    if len(samples) < 3:
        return None
    end, ref = samples[-1]
    if ref.std(axis=(0, 1)).max() < 5:  # no scene yet
        return None
    since = end
    for t, pixels in reversed(samples[:-1]):
        if since - t > .6 or abs(pixels - ref).mean() > 2:
            break
        since = t
    return round(since, 2) if end - since >= 1 else None


def page(folder):
    folder = Path(folder)
    rows = []
    sizes = set()
    screens = set()
    for version in VERSIONS:
        for api in BACKENDS:
            for mode in cases(version, api):
                name = key(version, api, mode)
                path = folder / (name + ".json")
                label = mode if mode in ("Plain", "Live") else "DLSS " + ("native" if mode == "NONE" else mode.lower().replace("_", " "))
                row = f"<tr><td>{version}<td>{api.title()}<td>{label}"
                if not path.exists():
                    rows.append(row + '<td colspan="7">No result. See the run log.')
                    continue
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if not isinstance(data, dict) or not ("skip" in data or ("size" in data and "screen" in data)):
                        raise ValueError()
                except (OSError, ValueError):
                    data = {"skip": "Incomplete result"}
                if "skip" in data:
                    rows.append(row + '<td colspan="7">' + escape(data["skip"]))
                    continue
                sizes.add(data["size"])
                screens.add(tuple(data["screen"]))
                for k in ("turn", "pan", "gap_ms", "clean_s", "memory_mib"):
                    value = data.get(k)
                    if value is None:
                        value = ("unsettled" if k == "clean_s" and mode != "Plain" else "—")
                    row += f"<td>{value}"
                row += "<td>" + escape(data["size"]) + "<td>"
                for phase in ("moving", "still"):
                    img = f"{name}-{phase}.png"
                    if (folder/img).is_file():
                        row += f'<a href="{img}">{phase}</a> '
                rows.append(row)
    warning = "<p><b>View sizes differ. Compare only matching sizes.</b></p>" if len(sizes) > 1 else ""
    if any(w < 3840 or h < 2160 for w, h in screens):
        warning += "<p><b>Below 4K. Check the Windows display resolution and the main monitor.</b></p>"
    if screens:
        warning += "<p>Full window in pixels " + ", ".join("%d × %d" % size for size in sorted(screens)) + "</p>"
    return f"""<!doctype html><meta charset="utf-8"><title>Fresing · 4K trial</title>
<style>body{{max-width:1180px;margin:3% auto;padding:0 2%;font:16px/1.45 Segoe UI,sans-serif;color:#142e3b}}
table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}td,th{{text-align:left;padding:6px;border-bottom:1px solid #ccdadd}}
th{{background:#163950;color:white}}a,b{{color:#00675e}}tr:nth-child(even){{background:#edf5f5}}p{{max-width:105ch}}</style>
<h1>Which Blender feels better at 4K?</h1>
<p>Same village and route. Aim for 60 frames/s in Plain, 30 in Live, no Live gap over 100 ms.
Open each pair at full size. Check the three wires, yellow rails, digits and red hose. Look for trails or lost detail.</p>
{warning}<table><tr><th>Blender<th>Drawing<th>View<th>Turn fps<th>Pan fps<th>Worst ms<th>Clean s<th>MiB<th>View pixels<th>Pictures
{''.join(rows)}</table>
<p>Live uses the app’s automatic noise removal. DLSS native uses no scaling. Frames count changed views drawn.
Clean estimates when the centre stays within two colour levels of the last view for at least a second.
A stable blur can pass. Unsettled means no clear reading within the wait. Memory is total NVIDIA usage on the card
at the stop, including other programs. A dash means unavailable or inapplicable.</p>
<h2>Your choice</h2>
<p><b>Stay on 5.2 LTS</b> if the gains are small, details suffer or tests are missing. Support runs to July 2028.
<b>Try 5.4 first</b> if DLSS helps but there are glitches or clicks go missing.
<b>Move to 5.3 now</b> only if it makes Live smooth and keeps the detail, after the menus and drawing checks pass.
Allow about 5–9 working days for a move and 3–6 more per later move, pending tests.</p>
<p>Nothing changes automatically. Share the Results folder privately and say which option you prefer.</p>"""


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root/"Compare.html").write_text(page(root), encoding="utf-8")
