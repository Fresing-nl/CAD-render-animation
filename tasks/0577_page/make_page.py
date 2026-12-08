"""Task 0577: writes the pick page (index.html) from tasks/0577/cards.json and the draft pictures in img/.

    python3 tasks/0577_page/make_page.py
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = json.load(open(os.path.join(HERE, "..", "0577", "cards.json"), encoding="utf-8"))
E = html.escape

CSS = """
:root{color-scheme:light}
*{box-sizing:border-box}
html,body{background:#fff;color:#1c2430;margin:0}
body{font-family:"IBM Plex Sans",Arial,sans-serif;max-width:1180px;margin:0 auto;padding:20px 18px 170px;line-height:1.45}
h1{font-size:25px;margin:0 0 4px}h2{font-size:19px;margin:30px 0 8px;border-bottom:2px solid #e3e7ee;padding-bottom:4px}
.lead{color:#4a5566;margin:4px 0}
.note{background:#f3f6fa;border:1px solid #d6dbe4;border-radius:6px;padding:10px 14px;font-size:14px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:16px}
.card{border:1px solid #d6dbe4;border-radius:8px;overflow:hidden;background:#fff;display:flex;flex-direction:column}
.card.on{border-color:#2d8a4e;box-shadow:0 0 0 2px #2d8a4e33}
.pic{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;background:#e9edf2;cursor:zoom-in;border:0;padding:0}
.pic img{width:100%;height:100%;object-fit:cover;display:block}
.body{padding:10px 14px 12px;display:flex;flex-direction:column;gap:6px;flex:1}
.top{display:flex;gap:8px;align-items:flex-start}
.top label{display:flex;gap:8px;align-items:flex-start;cursor:pointer;font-weight:700;font-size:16px;flex:1}
.top input{width:20px;height:20px;margin-top:2px;accent-color:#2d8a4e;flex:0 0 auto}
.star{color:#b06f00;font-weight:700;white-space:nowrap}
.id{font-family:"IBM Plex Mono",monospace;font-size:12px;color:#6a7484}
.what{font-size:14px;margin:0}
.facts{font-size:13px;color:#3d4757;margin:0;padding:0;list-style:none}
.facts li{margin:2px 0}.facts b{color:#1c2430}
.kit-yes{color:#24734a;font-weight:700}.kit-small{color:#9a5f08;font-weight:700}.kit-no{color:#a3262a;font-weight:700}
.kit-worker{color:#3d4a5c;font-weight:700}
.risk{font-size:13px;color:#6a4a00;background:#fff8e8;border-radius:4px;padding:4px 8px;margin:0}
.cnote{width:100%;font:inherit;font-size:13px;padding:5px 7px;border:1px solid #c4ccd7;border-radius:4px;background:#fff;color:#1c2430}
#bar{position:fixed;left:0;right:0;bottom:0;background:#1c2430;color:#fff;padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;z-index:5}
#bar code{flex:1 1 260px;min-width:0;background:#2c3646;color:#fff;padding:6px 10px;border-radius:4px;font-size:13px;overflow-x:auto;white-space:nowrap;user-select:all}
#bar input{flex:1 1 200px;min-width:0;padding:6px;background:#fff;color:#1c2430;border:0;border-radius:4px;font:inherit;font-size:14px}
#bar button{padding:7px 16px;font-weight:700;cursor:pointer;background:#fff;color:#1c2430;border:0;border-radius:4px;font:inherit}
#bar small{color:#c3ccd9;flex:1 1 100%}
#zoom{position:fixed;inset:0;background:rgba(10,14,20,.92);display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out;padding:10px}
#zoom.open{display:flex}#zoom img{max-width:100%;max-height:100%;border-radius:4px}
#zoom p{position:absolute;bottom:8px;left:0;right:0;text-align:center;color:#fff;font-size:14px;margin:0;padding:0 10px}
table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #d6dbe4;padding:4px 8px;text-align:left;vertical-align:top}th{background:#f3f5f9}
.scroll{overflow-x:auto}
"""

JS = """
const ids=[...document.querySelectorAll('.card')].map(c=>c.dataset.id);
function line(){
  const picked=[...document.querySelectorAll('.card input[type=checkbox]:checked')].map(b=>b.closest('.card'));
  const parts=picked.map(c=>{const n=c.querySelector('.cnote').value.trim().replace(/\\s+/g,' ');return n?`${c.dataset.id} (${n})`:c.dataset.id;});
  const note=document.getElementById('note').value.trim().replace(/\\s+/g,' ');
  document.querySelectorAll('.card').forEach(c=>c.classList.toggle('on',c.querySelector('input[type=checkbox]').checked));
  const mins=picked.reduce((s,c)=>s+Number(c.dataset.min||0),0);
  document.getElementById('time').textContent=`${picked.length} picked · about ${mins} min on the RTX 3090 (estimate, kit rules)`;
  const t=`0577 picks: ${parts.length?parts.join(', '):'none'} · note: ${note||'-'}`;
  document.getElementById('line').textContent=t;return t;
}
document.addEventListener('input',line);document.addEventListener('change',line);
document.getElementById('copy').addEventListener('click',async()=>{
  const t=line();let ok=false;
  try{await navigator.clipboard.writeText(t);ok=true;}catch(e){}
  if(!ok){const r=document.createRange();r.selectNodeContents(document.getElementById('line'));const s=getSelection();s.removeAllRanges();s.addRange(r);try{ok=document.execCommand('copy');}catch(e){}}
  const b=document.getElementById('copy');b.textContent=ok?'Copied':'Select + copy';setTimeout(()=>b.textContent='Copy',1600);
});
const zoom=document.getElementById('zoom');
document.querySelectorAll('.pic').forEach(p=>p.addEventListener('click',()=>{
  zoom.querySelector('img').src=p.querySelector('img').src;zoom.querySelector('p').textContent=p.dataset.cap;zoom.classList.add('open');}));
zoom.addEventListener('click',()=>zoom.classList.remove('open'));
document.addEventListener('keydown',e=>{if(e.key==='Escape')zoom.classList.remove('open');});
line();
"""


def kit_class(k):
    return {"yes": "kit-yes", "small": "kit-small", "worker": "kit-worker"}.get(k, "kit-no")


def card(c):
    star = '<span class="star">★ recommended</span>' if c.get("star") else ""
    checked = " checked" if c.get("star") else ""
    facts = [f'<li><b>Model:</b> {E(c["model"])}</li>',
             f'<li><b>Kit on 0.2.403:</b> <span class="{kit_class(c["kit"])}">{E(c["kit_text"])}</span></li>',
             f'<li><b>Makes:</b> {E(c["makes"])}</li>',
             f'<li><b>Time on the RTX 3090:</b> about {c["minutes"]} min (estimate)</li>']
    risk = f'<p class="risk">{E(c["risk"])}</p>' if c.get("risk") else ""
    return f"""<article class="card" data-id="{E(c['id'])}" data-min="{c['minutes']}">
<button class="pic" type="button" data-cap="{E(c['title'])} – {E(c.get('cap', 'draft, 1280 px, Cycles on the processor'))}"><img src="img/{E(c['id'])}.jpg" alt="{E(c['title'])}" loading="lazy" width="1280" height="720"></button>
<div class="body">
<div class="top"><label><input type="checkbox"{checked} aria-label="Pick {E(c['title'])}">{E(c['title'])}</label>{star}</div>
<span class="id">{E(c['id'])}</span>
<p class="what">{E(c['what'])}</p>
<ul class="facts">{''.join(facts)}</ul>
{risk}
<input class="cnote" type="text" placeholder="Note on this one (optional)" aria-label="Note on {E(c['title'])}">
</div></article>"""


def main():
    cards = CARDS["cards"]
    body = "\n".join(card(c) for c in cards)
    intro = "".join(f"<p class=\"lead\">{E(p)}</p>" for p in CARDS["intro"])
    notes = "".join(f"<li>{E(p)}</li>" for p in CARDS["notes"])
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>0577 – More examples to render: pick</title>
<meta name="claude:search" content="A pick page of fifteen proposed render scenes for an engineering render app: cranes lifting on a quay, an offshore wind turbine in a storm, a turbine at sunset, milling with coolant, a machine taken apart, a demo ship. Each card shows a draft picture, what it shows, the model and licence and an estimated render time; tick the scenes you want and copy one line with the picks.">
<style>{CSS}</style>
</head>
<body>
<h1>More examples to render – pick for Tuesday night</h1>
{intro}
<div class="note"><b>How to pick:</b> tick the scenes you want (the ★ ones are ticked already), add a note if you like,
then press <b>Copy</b> at the bottom and paste the line into the lead chat. Click a picture to see it large.
The pictures are <b>drafts</b> made tonight with the real app on a 4-core machine without a graphics card
(1280 px, 48 samples) – the framing is true, the light and noise are not final.</div>
<h2>The scenes</h2>
<div class="grid">
{body}
</div>
<h2>Good to know</h2>
<ul>{notes}</ul>
<div id="zoom" role="dialog" aria-label="Picture"><img alt=""><p></p></div>
<div id="bar"><code id="line">0577 picks: …</code><input id="note" type="text" placeholder="Note for the lead (optional)" aria-label="Note">
<button id="copy" type="button">Copy</button><small id="time"></small></div>
<script>{JS}</script>
</body>
</html>
"""
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    missing = [c["id"] for c in cards if not os.path.isfile(os.path.join(HERE, "img", c["id"] + ".jpg"))]
    print(f"{len(cards)} cards" + (f"; pictures missing: {', '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
