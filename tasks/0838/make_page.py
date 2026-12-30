"""The owner's page of 0838d round 2: python tasks/0838/make_page.py <folder with new_*.jpg, today_*.jpg> <clip.mp4> <self-contained copy>"""
import base64
import html
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "0838d_page")
CSS = """:root{color-scheme:light}*{box-sizing:border-box}html,body{background:#fff}
body{margin:0;color:#1c2330;font:16px/1.5 system-ui,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:1400px;margin:0 auto;padding:16px 16px 60px}h1{font-size:1.5rem;line-height:1.25}
h2{margin:2.4rem 0 .6rem;border-bottom:2px solid #479B29;font-size:1.2rem}h3{font-size:1.02rem;margin:1.2rem 0 .4rem}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0}figure{margin:0}
img,video{width:100%;height:auto;display:block;border:1px solid #d5dae1}figcaption{font-size:.88rem;color:#4b5563}
dl{display:grid;grid-template-columns:130px 1fr;gap:4px 12px;background:#f5f7fa;border-left:4px solid #479B29;padding:10px 12px}
dt{font-weight:700}dd{margin:0}@media(max-width:640px){.row,dl{grid-template-columns:1fr}dd{margin-bottom:6px}}"""
PARTS = [
    ("The fast boat (RIB, 9 m, 28 knots)", ("Waves that spread out for a while behind a fast boat, and white water that looks real.",
     "Two smooth ridges run out on both sides on calm water, with real height for about 300 m, 30 boat lengths. Three separate bands of white start beside the hull, tear into lace and drift apart. In a bend everything follows, the outer side thicker.",
     "Drops that fly through the air. The boat itself is a simple trial model.",
     "Your OK, then it goes into the next version."),
     [("From above", "rib_top"), ("Looking back from the stern, calm water", "rib_deck"), ("The whole wake, calm water", "rib_trail"),
      ("In a bend (she set off from standstill at the right: her wake begins there)", "rib_bend_0400")]),
    ("The crew boat (24 m, 30 knots)", ("The same for a larger fast boat.", "Same bands and ridges, in her own size.",
     "A second boat in the same scene gets the hollow behind her only with 0839d.", "Goes along with the RIB."),
     [("From behind", "crew_quarter"), ("From above", "crew_top")]),
    ("Large, slow ships", ("Your second point: does it also hold for larger, slower ships?",
     "FOUR of the four tried: 90 m at 8 knots, 150 m at 12, 230 m at 16, a towed barge of 91 m at 5. Little white: a wave at the bow, thin threads of foam along the hull, churned water behind the stern, low waves running out. Every ship has her own pattern.",
     "The bow wave is low. The crosswise waves behind the stern are weak and hardly to be seen from above. The barge's waves are only a few centimetres high, and no water piles up in front of her flat bow.",
     "Your OK, or say which ship looks wrong."),
     [(f"{n} – {v}", f"{k}_{f}") for k, n in (("coaster", "90 m, 8 knots"), ("tanker", "150 m, 12 knots"), ("bulk", "230 m, 16 knots"), ("barge", "Towed barge, 5 knots"))
      for v, f in (("from above", "shiptop"), ("from the side", "side"))] + [("230 m, 16 knots – from the bow", "bulk_shipbow")]),
]


def lines(four):
    return "<dl>" + "".join(f"<dt>{t}:</dt><dd>{html.escape(v)}</dd>" for t, v in zip(("Meant to reach", "Reached", "Not part of it", "Next"), four)) + "</dl>"


def main(pics, clip, alone):
    os.makedirs(OUT, exist_ok=True)

    def pic(name):
        subprocess.run(["convert", f"{pics}/{name}.jpg", "-strip", "-quality", "80", f"{OUT}/{name}.jpg"], check=True)
        return f'<a href="{name}.jpg"><img loading="lazy" src="{name}.jpg" alt="{name}"></a>'
    subprocess.run(["cp", clip, f"{OUT}/ridges.mp4"], check=True)
    body = ["<h1>0838d · The fast-boat wake, second round</h1>",
            lines(("The wake behind a fast boat should look real, spread out for a while, and hold for large slow ships too.",
                   "Both of your points are done: the waves have real height and run out for a while, and four large ships were tried. The left picture is the round you saw, the right one is new. Click a picture for its full size.",
                   "Pictures take longer to render than last round: about 15 % for the RIB from above, 20 to 35 % for the 230 m ship (on the test machine, not on your PC). The 3D web page shows the new waves only as light and shade, not the new white. The hollow behind a second boat comes with 0839d.",
                   "After your OK: the full test run, then the next version.")),
            "<h2>The ridges running out (clip)</h2>",
            '<video src="ridges.mp4" controls loop muted playsinline preload="metadata"></video>',
            "<p>The RIB passes under the camera on calm water, at 28 knots.</p>"]
    for title, four, rows in PARTS:
        body += [f"<h2>{title}</h2>", lines(four)]
        for cap, name in rows:
            body.append(f'<h3>{cap}</h3><div class="row">' + "".join(
                f"<figure>{pic(w + '_' + name)}<figcaption>{t}</figcaption></figure>" for w, t in (("today", "Last round"), ("new", "New"))) + "</div>")
    page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>0838d · The fast-boat wake, second round</title><style>{CSS}</style></head><body><main>" + "\n".join(body) + "</main></body></html>")
    open(f"{OUT}/index.html", "w", encoding="utf-8").write(page)

    def inline(m):
        f, kind = m.group(1), "video/mp4" if m.group(1).endswith("mp4") else "image/jpeg"
        data = subprocess.run(["convert", f"{OUT}/{f}", "-resize", "1600x", "-quality", "78", "jpg:-"], check=True, capture_output=True).stdout \
            if kind == "image/jpeg" else open(f"{OUT}/{f}", "rb").read()
        return f'src="data:{kind};base64,{base64.b64encode(data).decode()}"'
    page = re.sub(r'<a href="[^"]+">(<img[^>]+>)</a>', r"\1", page).replace(" Click a picture for its full size.", "")
    open(alone, "w", encoding="utf-8").write(re.sub(r'src="([^"]+)"', inline, page))


if __name__ == "__main__":
    main(*sys.argv[1:])
