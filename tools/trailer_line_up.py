"""A line-up of random trailers, behind trucks and parked (task 0884l): one picture each and a page the owner ticks. The sister of ``truck_line_up.py``, which draws them.

    ~/venv/bin/python tools/trailer_line_up.py --out tasks/0884_page/l                (about 60 pictures)
    ~/venv/bin/python tools/trailer_line_up.py --out /tmp/l --uses heavy,bales --each 2 --width 480

They are what ``trailer_uses`` draws from the numbers in their names: nothing is chosen by hand.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
ROWS = (("row_port", {"place": "port"}, False), ("row_curtain", {"use": "curtain"}, True), ("row_site", {"place": "site"}, False), ("row_shipyard", {"place": "shipyard"}, False))

PARKED = ("storage", "small", "container", "powder", "wind_parts", "machines")        # (what looks different on its legs)


def train(sp: dict) -> list:
    """[(spec, x, y)]: the truck, its trailers, and the escort cars that go along."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import spec as SP, trailer_uses as U
    row = [(v, x, 0.0) for v, x in SP.train(sp)]            # (van_draft: the only van there is until 0887)
    if V.get(sp["kind"]).group == "trailer" or not isinstance(sp.get("trailer"), dict):
        return row
    cars, sizes = U.escorts(sp), [(V.design_of(v).size(v), x) for v, x, _y in row]
    for k in range(sum(cars.values())):
        van = {**V.random_spec(700 + k, {"design": "van_draft", "colours": ["RAL 9010"], "dirt": .1}), "state": "WORKING"}
        z = V.design_of(van).size(van)
        ahead = k < cars["front"]
        row.append((van, max(s.front + x for s, x in sizes) + 4.0 - z.rear if ahead else min(s.rear + x for s, x in sizes) - 4.0 - z.front, 0.0))
    return row


def draw_list(uses: list, each: int, first: int) -> list:
    """[(name, spec or row)]: of each use the first numbers whose start, body, load or truck differ; behind a truck, then parked, then rows."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import trailer_uses as U
    hold = {"truck": {"design": tuple(d.id for d in V.designs_of("truck", offered=False) if d.frame is not None)}, "design": tuple(sorted(U.designs()))}
    out = []
    for behind in (True, False):
        for q, u in enumerate(U.uses(behind=behind, long_sets=True)):
            if uses and u.id not in uses:
                continue
            seen, start, many = set(), first + 100 * q, each if behind else 3 if u.id == "storage" else 1
            if not behind and u.id not in PARKED and not uses:
                continue
            for n in range(start, start + 90):
                sp = (U.random_combination if behind else U.random_trailer)(n if behind else n + 5000, {**hold, "use": u.id})
                t = sp["trailer"] if behind else sp
                key = {(t["design"], t.get("body"), t.get("load"))} | ({sp["design"]} if behind else set())
                if key & seen if n < start + 25 else str(sp) in seen:
                    continue
                seen |= key | {str(sp)}
                out.append((f"{u.id}_{n}" if behind else f"parked_{u.id}_{n + 5000}", sp))
                many -= 1
                if not many:
                    break
    for k, (name, h, fleet) in enumerate(ROWS):
        if not uses:
            row = U.several(6, first + 2 + 10 * k, {**h, "design": hold["design"]}, fleet=fleet)
            out.append((name, [(t, 0.0, 3.6 * n) for n, t in enumerate(row)]))
    return out


def words(sp) -> str:
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import trailer_uses as U
    if not isinstance(sp, dict):
        return f"{len(sp)} parked side by side"
    small = lambda t: V.title(t)[:1].lower() + V.title(t)[1:]                    # noqa: E731
    say, t = V.title(sp), sp.get("trailer")
    while isinstance(t, dict):
        say, t = say + " + " + small(t), t.get("trailer")
    cars = U.escorts(sp)
    n = sum(cars.values()) if sp.get("trailer") and V.get(sp["kind"]).group != "trailer" else 0
    return f"{say}, {U.length(sp):.1f} m" + (f", {n} escort car{'s' if n > 1 else ''}" if n else "")


def page(rows: list, folder: str) -> None:
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import trailer_uses as U
    body, last = [], ""
    for name, sp in rows:
        head = "Parked side by side" if name.startswith("row_") else "Parked alone" if name.startswith("parked_") else U.use(sp["use"]).label
        if head != last:
            body.append(f"{'</div>' if last else ''}<h2>{html.escape(head)}</h2><div class=row>")
            last = head
        more = f"{html.escape(U.use(sp['use']).label)}: " if name.startswith("parked_") else ""
        body.append(f"<figure><a href='img/{name}.jpg'><img loading=lazy src='img/{name}.jpg' alt=''></a><figcaption>{more}{html.escape(words(sp))}<br><label><input type=checkbox data-n='{name}'> odd</label> "
                    f"<input class=say data-n='{name}' placeholder='what is odd'></figcaption></figure>")
    missing = ", ".join(u.label[:1].lower() + u.label[1:] for u in U.USES if not u.ways)
    text = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Random trailers</title>
<style>body{{font:16px/1.45 system-ui,sans-serif;margin:0 auto;max-width:1500px;padding:16px 16px 90px;background:#fff;color:#1c1f22}}h2{{margin:26px 0 8px;font-size:20px}}
.row{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:14px}}figure{{margin:0}}img{{width:100%;border-radius:6px;display:block}}figcaption{{font-size:14px;margin-top:4px}}
.say{{width:60%;font:inherit}}#bar{{position:fixed;left:0;right:0;bottom:0;background:#1c1f22;color:#fff;padding:12px 16px}}button{{font:inherit;padding:6px 16px;margin-right:12px}}</style>
<h1>Random trailers, by what they are for</h1>
<p>Nothing here is chosen by hand: the app drew these {len(rows)} pictures from numbers. Look at <b>what goes together</b> – trailer, truck, load, axles, colours, things on it. The shapes are still the first ones; the better ones come from the other tasks.
Wooden crates stand for loads that are not made yet.</p>
<p>Not here yet, because their bodies are not made: {html.escape(missing)}. A small trailer stands alone: no car or van has a tow ball yet. Heavy haulage should have a truck with four axles.</p>
{''.join(body)}</div>
<div id=bar><button onclick="go()">Copy</button><span id=out>Tick what is odd, then Copy, and paste it in the chat. Nothing ticked = all right.</span></div>
<script>function go(){{const o=[];document.querySelectorAll('input[type=checkbox]').forEach(c=>{{const s=document.querySelector('.say[data-n="'+c.dataset.n+'"]').value.trim();if(c.checked||s)o.push(c.dataset.n+(s?': '+s:''))}});
const t='0884l line-up: '+(o.length?'odd: '+o.join('; '):'all right');document.getElementById('out').textContent=t;navigator.clipboard&&navigator.clipboard.writeText(t)}}</script></html>"""
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)
    if all(os.path.exists(os.path.join(folder, "img", n + ".jpg")) for n, _sp in rows):       # the same page as one file, to send
        import base64
        for n, _sp in rows:
            with open(os.path.join(folder, "img", n + ".jpg"), "rb") as f:
                data = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
            text = text.replace(f"<a href='img/{n}.jpg'><img loading=lazy src='img/{n}.jpg' alt=''></a>", f"<img src='{data}' alt=''>")
        with open(os.path.join(folder, "random-trailers.html"), "w", encoding="utf-8") as f:
            f.write(text)
    json.dump({n: V.write(sp) if isinstance(sp, dict) else [V.write(t) for t, _x, _y in sp] for n, sp in rows}, open(os.path.join(folder, "trailers.json"), "w"), indent=0)


def main() -> None:
    import bpy                                                         # noqa: F401  (the shapes need its mathutils)
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--out", required=True)
    a.add_argument("--uses", default="")
    a.add_argument("--each", type=int, default=2)
    a.add_argument("--first", type=int, default=1, help="the first number")
    a.add_argument("--width", type=int, default=800)
    a.add_argument("--samples", type=int, default=12)
    a.add_argument("--part", default="", help="(for itself) 0/3")
    a.add_argument("--only", default="", help="names of single pictures to draw again")
    a.add_argument("--page", action="store_true", help="the page alone, no pictures")
    o = a.parse_args()
    rows = draw_list([u for u in o.uses.split(",") if u], o.each, o.first)
    img = os.path.join(o.out, "img")
    os.makedirs(img, exist_ok=True)
    if o.only:
        rows = [r for r in rows if r[0] in o.only.split(",")]
    if o.part:
        import truck_line_up as L
        L.words = words
        k, n = (int(x) for x in o.part.split("/"))
        return L.pictures([(n + ".jpg", sp) for n, sp in rows[k::n]], img, o.width, o.samples)
    if not o.only:
        page(rows, o.out)
    if o.page:
        return print(len(rows), "pictures")
    n = min(4, len(rows))
    jobs = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "--part", f"{k}/{n}"]) for k in range(n)]
    if any([j.wait() for j in jobs]):
        raise SystemExit("a picture failed")
    return None


if __name__ == "__main__":
    main()
