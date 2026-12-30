"""Writes the page of task 1015d from the pictures of ``tools/yard_pictures.py``: python3 make_page.py <folder with the pictures>."""
import html
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
PLACES = [("scene_quay", "A quay", "Fish boxes, a net, crab pots, bollards, fenders, a buoy ashore, containers – and the pool, the weeds and the rubbish between them."),
          ("scene_base", "An offshore base", "Reels, drums, pipes, gas racks, a tank container, a lifting beam on its stands, a grillage, chain."),
          ("scene_yard", "An industrial yard", "Pallets, tanks in cages, drums, formwork, concrete pipes, silos, steel racks, a site office, a waste skip.")]
FAMILIES = [("family_quay_0", "Quay: bollards, rope, water post, fish boxes"), ("family_quay_1", "Quay: ropes, chain, capstan, hose reel, fuel post"),
            ("family_quay_2", "Quay: anchors, crab pots, tyres, shore power, rail stop"), ("family_quay_3", "Quay: anchor, ladder top, fender, mooring buoy, lifebuoy, signs"),
            ("family_quay_4", "Quay: net, office, gangway on wheels, fender, buoys"),
            ("family_port_0", "Port: big bags, cable drum, gas rack, chain stopper, steel for sea fastening"), ("family_port_1", "Port: grabs, reel, lifting basket, timber"),
            ("family_port_2", "Port: containers, pipes, lifting beam, grillage"), ("family_port_3", "Port: conveyor, heap, pipe rack, hopper"),
            ("family_yard_0", "Yard: pallets, tank in a cage, gas bottles, coil, drums, picnic table"), ("family_yard_1", "Yard: barriers, scaffold, generator, gas cage"),
            ("family_yard_2", "Yard: formwork, plates, concrete blocks, shelters, transformer, skip"), ("family_yard_3", "Yard: site hut, tank, skips, steel rack, height gate, container"),
            ("family_yard_4", "Yard: loading ramp, truck wash, weighbridge, silo"),
            ("family_traces_0", "On the ground: sand, weeds, oil, cloth"), ("family_traces_1", "On the ground: strap, litter, tyre marks, pool")]
LINES = [("Meant to reach", "Give quays, ports, offshore bases and industrial yards the things that really stand and lie there, so such a place looks used."),
         ("Reached", "75 things, each in several forms and sizes, from brand new to forgotten. The three places below are made only from them (and the app's people)."),
         ("Not part of it", "The app does not put them in your places by itself yet: that is 1015e. The ground, water and sky here are only a stage for the pictures. The fine close-up forms come into your renders by themselves with 0918."),
         ("Next", "After your OK the things go into the app; then 1015e places them.")]


def picture(src: Path, name: str, wide: int = 1600) -> str:
    out = HERE / "img" / f"{name}.jpg"
    subprocess.run(["convert", str(src / f"{name}.png"), "-resize", f"{wide}x>", "-quality", "86", str(out)], check=True)
    return f"img/{name}.jpg"


def figure(src, name, title, text="") -> str:
    p = picture(src, name)
    return (f'<figure><a href="{p}"><img loading="lazy" src="{p}" width="1600" height="900" alt="{html.escape(title)}"></a>'
            f"<figcaption><b>{html.escape(title)}</b>{'<br>' + html.escape(text) if text else ''}</figcaption></figure>")


def main() -> None:
    src = Path(sys.argv[1])
    closes = sorted((HERE / "img").glob("close_*.jpg"))
    for old in closes:
        old.unlink()
    names = [line.split("|") for line in (HERE / "closes.txt").read_text().split("\n") if line]
    small = []
    for name, title in names:
        p = picture(src, name, 960)
        small.append(f'<figure><a href="{p}"><img loading="lazy" src="{p}" width="960" height="720" alt="{html.escape(title)}"></a><figcaption>{html.escape(title)}</figcaption></figure>')
    top = "".join(f"<p><b>{a}:</b> {html.escape(b)}</p>" for a, b in LINES)
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Things for quays, ports and yards (1015d)</title><meta name="claude:search" content="A picture page of 3D things for quays, ports and industrial yards: three places put together by hand, one of them in grey, sixteen things from 3 metres and all of them in groups. The reader looks through the pictures and says whether they are good enough.">
<style>:root{{color-scheme:light dark;--bg:light-dark(#fff,#12171c);--ink:light-dark(#252e36,#e9edf0);--soft:light-dark(#55606a,#a9b4bd)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif}}
main,header>div{{max-width:1500px;margin:auto;padding:24px max(3vw,16px)}}header{{background:#1a2027;color:#e9edf0}}h1{{font-size:34px;line-height:1.15;margin:0 0 12px}}h2{{font-size:25px;margin:36px 0 12px}}
p{{margin:0 0 8px;max-width:80ch}}img{{display:block;width:100%;height:auto;border-radius:4px;background:#1a2027}}figure{{margin:0 0 22px}}figcaption{{font-size:15px;color:var(--soft);margin-top:5px}}
.two{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,560px),1fr));gap:4px 18px}}.four{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr));gap:4px 14px}}</style></head><body>
<header><div><h1>Things for quays, ports and industrial yards (1015d)</h1>{top}</div></header><main>
<h2>Three places, put together by hand</h2>{"".join(figure(src, *q) for q in PLACES)}
<h2>The yard without its colours</h2>{figure(src, "scene_yard_grey", "The same yard in grey: only the shapes")}
<h2>From 3 metres</h2><div class="four">{"".join(small)}</div>
<h2>The things together, seen by somebody standing there</h2><p>The lamp mast is 12 m high: it stands in the picture of the quay.</p><div class="two">{"".join(figure(src, *q) for q in FAMILIES)}</div>
</main></body></html>'''
    (HERE / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
