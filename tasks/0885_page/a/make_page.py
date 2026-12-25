"""The page of task 0885a from the pictures of ``tools/vehicle_levels.py``: make_page.py <today> <new> <normal> <street folder> [--one FILE]"""
import base64
import glob
import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {"truck": "Truck", "semi_curtain": "Curtain trailer", "van": "Van"}
LEVEL = {"near": "Normal", "light": "Traffic", "distant": "Distant (new)", "far": "Far"}
STYLE = """body{font:16px/1.5 system-ui,sans-serif;margin:0 auto;max-width:1500px;padding:24px;background:#f4f5f6;color:#1c2126}h1{font-size:28px;margin:0 0 8px}h2{margin:44px 0 4px}
h3{font-size:17px;margin:26px 0 6px}.row{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}figure{margin:0;background:#fff;border-radius:6px;overflow:hidden}figcaption{padding:6px 10px;font-size:14px;color:#49525b}
img{display:block;width:100%;image-rendering:pixelated}.film{overflow-x:auto;display:flex;gap:26px;align-items:end;margin:8px 0 10px}.film span{flex:none}.film img{width:auto;max-width:none;image-rendering:auto}.film span{font-size:13px;color:#49525b}
table{border-collapse:collapse;background:#fff;border-radius:6px}td,th{padding:7px 14px;text-align:right;border-bottom:1px solid #e3e6e9}td:first-child,th:first-child{text-align:left}.wide img{image-rendering:auto}
@media(prefers-color-scheme:dark){body{background:#16191c;color:#e4e7ea}figure,table{background:#21262b}figcaption,.film span{color:#a9b2ba}td,th{border-color:#333a41}}"""


def take(folder, kind, d):
    f = sorted(glob.glob(os.path.join(folder, f"{kind}_*_{d:03d}_*.png")))[0]
    return f, re.search(r"_(\w+?)\.png$", f[f.rfind("_"):]).group(1)


def main():
    today, new, normal, street = sys.argv[1:5]
    img = os.path.join(HERE, "img")
    out = []
    for kind, name in NAMES.items():
        out.append(f"<h2>{name}</h2>")
        for d in (25, 60, 70, 150, 250, 400):
            small, large = [], []
            for who, folder in (("Today", today), ("New", new), ("Close-by shape, as a yardstick", normal)):
                f, level = take(folder, kind, d)
                to = f"{kind}_{d:03d}_{('today', 'new', 'normal')[len(large)]}"
                w, h = map(int, subprocess.run(["identify", "-format", "%w %h", f], capture_output=True, text=True, check=True).stdout.split())
                to += ".jpg" if w > 260 else ".png"                     # (enlarged, a small one shows its squares: kept as it is)
                subprocess.run(["convert", f, "-strip", "-quality", "88", os.path.join(img, to)], check=True)
                small.append(f'<span><img src="img/{to}" width="{w}" height="{h}" alt=""><br>{who.split(",")[0]}</span>')
                large.append(f'<figure><img src="img/{to}" alt="{name}, {d} m, {who}"><figcaption><b>{who}</b> · {LEVEL[level]}</figcaption></figure>')
            out.append(f"<h3>{d} m</h3><div class='film'>{''.join(small)}</div><div class='row'>{''.join(large)}</div>")
    a, b = (json.load(open(os.path.join(street, x + ".json"))) for x in ("old", "new"))
    rows = [("Triangles drawn", "triangles drawn", 1e-6, "{:.2f} million"), ("Placing them all", "place s", 1, "{:.0f} s"), ("Project file", "file MB", 1, "{:.1f} MB"), ("Memory, project open", "memory after placing MB", 1, "{:.0f} MB"),
            ("Most memory while rendering", "peak MB", 1, "{:.0f} MB"), ("One frame while playing", "frame ms", 1, "{:.0f} ms"), ("One picture (960 × 540, 32 samples)", "render s", 1, "{:.0f} s")]
    get = lambda r, k: min(r[k]) if isinstance(r[k], list) else r[k]                       # noqa: E731
    table = "".join(f"<tr><td>{n}</td><td>{t.format(get(a, k) * m)}</td><td>{t.format(get(b, k) * m)}</td></tr>" for n, k, m, t in rows)
    for x in ("old", "new"):
        subprocess.run(["convert", os.path.join(street, x + ".png"), "-strip", "-quality", "90", os.path.join(img, f"street_{x}.jpg")], check=True)
    page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Vehicles from further away (0885a)</title><style>{STYLE}</style>
<h1>Vehicles from further away</h1>
<p>Each distance twice: first exactly as large as in a film picture (1920 wide, 40° lens), below it enlarged. Left today, middle the new shape, right the shape for close by: the closer the middle is to the right, the better.</p>
<h2>A lorry park with 686 vehicles</h2><p>186 stand between 25 and 70 m, 500 between 70 and 250 m.</p>
<div class="wide"><figure><img src="img/street_old.jpg" alt="Street, today"><figcaption><b>Today</b></figcaption></figure><br><figure><img src="img/street_new.jpg" alt="Street, new"><figcaption><b>New</b></figcaption></figure></div>
<h3>What it costs (test machine, 4 cores, no graphics card)</h3><table><tr><th></th><th>Today</th><th>New</th></tr>{table}</table>
<p>A vehicle of a kind the app has not made before takes 10 – 20 s the first time (today 4 – 8 s); after that it is kept and is there at once.</p>
{''.join(out)}"""
    open(os.path.join(HERE, "index.html"), "w").write(page)
    if "--one" in sys.argv:
        kind = {"png": "png", "jpg": "jpeg"}
        page = re.sub(r'src="(img/[^"]+)"', lambda m: f'src="data:image/{kind[m[1][-3:]]};base64,{base64.b64encode(open(os.path.join(HERE, html.unescape(m[1])), "rb").read()).decode()}"', page)
        open(sys.argv[sys.argv.index("--one") + 1], "w").write(page)


main()
