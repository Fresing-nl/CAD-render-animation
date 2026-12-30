"""Writes index.html of the blind page (task 1001c). Run it in this folder: python3 make_page.py"""
import html
import json
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
e = html.escape


def size(p):
    b = open(p, "rb").read()
    i = 2
    while True:
        k, n = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= k <= 0xC3:
            return struct.unpack(">HH", b[i + 5:i + 9])[::-1]
        i += 2 + n


SHOTS = [("1_page", "The whole machine", "Mast upright, the hammer on its pile."), ("2_near", "From about 5 m", "Standing beside the cab."), ("3_cab", "The cab", "Close by, from a little above."),
         ("4_hammer", "The hammer", "On top of its pile."), ("5_head", "The top of the mast", "The wheels the ropes run over."), ("6_lean", "Leaning back 18°, hammer down", "The same lean and the same height of the hammer. Look at the hoses and the ropes too.")]
D = json.load(open(os.path.join(HERE, "facts.json"), encoding="utf-8"))


def picks(n, said, more=()):
    r = "".join(f'<label><input type="radio" name="p{n}" id="p{n}{k}" value="{k}"><span>{t}</span></label>' for k, t in (("A", "A"), ("B", "B"), ("C", "C"), ("same", "No difference")))
    return f'<fieldset><legend>{said}</legend><div class="r">{r}</div></fieldset><input type="text" id="t{n}" data-n="{n}" placeholder="A remark (optional)" aria-label="A remark on picture {n}">'


def shot(n, f, title, said):
    figs = ""
    for k in "ABC":
        w, h = size(os.path.join(HERE, "img", f"{k}_{f}.jpg"))
        figs += f'<figure><figcaption>{k}</figcaption><a href="img/{k}_{f}.jpg"><img src="img/{k}_{f}.jpg" width="{w}" height="{h}" loading="{"eager" if n == 1 else "lazy"}" alt="Machine {k}: {e(title)}"></a></figure>'
    return f'<section class="d"><h2>{n} · {e(title)}</h2><p>{e(said)}</p><div class="three">{figs}</div>{picks(n, "Which is best here?")}</section>'


def table(rows):
    head, *body = rows
    return f'<div class="scroll"><table><thead><tr>{"".join(f"<th>{e(c)}</th>" for c in head)}</tr></thead><tbody>{"".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in r) + "</tr>" for r in body)}</tbody></table></div>'


STYLE = """:root{color-scheme:light dark;--bg:light-dark(#fff,#12171c);--ink:light-dark(#252e36,#e9edf0);--soft:light-dark(#55606a,#a9b4bd);--line:light-dark(#ccd3d9,#36424c);--fill:light-dark(#e8f4e2,#1d3117);--deep:#1a2027}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif;padding-bottom:150px}
.band{padding:28px max(4vw,16px)}.in{max-width:1500px;margin:auto}.top{background:var(--deep);color:#e9edf0}h1{font-size:36px;line-height:1.1;margin:0 0 14px}h2{font-size:25px;margin:0 0 6px}h3{font-size:20px;margin:26px 0 8px}p,li{max-width:75ch}p{margin:0 0 10px}
dl{display:grid;grid-template-columns:max-content 1fr;gap:6px 18px;margin:0;max-width:95ch}dt{font-weight:700}dd{margin:0}
.d{border:2px solid var(--line);border-radius:8px;padding:18px;margin:0 0 24px}.d:has(input[type=radio]:checked){border-color:#479b29}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:12px 0 14px}figure{margin:0}figcaption{font-weight:700;font-size:22px;line-height:1.3}img{display:block;width:100%;height:auto;border-radius:4px;background:#1a2027}
fieldset{border:0;padding:0;margin:0 0 12px}legend{font-weight:700;padding:0;margin-bottom:6px}.r{display:flex;flex-wrap:wrap;gap:8px}.r label{display:flex;gap:10px;align-items:center;min-height:48px;padding:0 18px 0 14px;border:1px solid var(--line);border-radius:4px;cursor:pointer;font-weight:600}.r input{width:22px;height:22px;accent-color:#479b29;margin:0}.r label:has(:checked){background:var(--fill);border-color:#479b29}
input[type=text]{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:10px 12px;border:1px solid #55606a;border-radius:4px;background:#fff;color:#252e36;width:100%}
summary{cursor:pointer;font-weight:700;font-size:21px;min-height:48px;display:flex;align-items:center}summary::before{content:"+";width:1.2em}details[open] summary::before{content:"–"}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:16px;margin:0 0 14px}th,td{text-align:left;padding:7px 12px 7px 0;border-bottom:1px solid var(--line);vertical-align:top}
input:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid #2a7fd0;outline-offset:3px}
#bar{position:fixed;inset:auto 0 0 0;background:var(--deep);color:#e9edf0;padding:10px 16px;border-top:3px solid #479b29}#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center}#out{font-size:14px;line-height:1.4;max-height:4.2em;overflow:auto;overflow-wrap:anywhere}
button{font:600 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:4px;border:1px solid #479b29;background:#479b29;color:#0c1408;cursor:pointer}
@media(max-width:700px){h1{font-size:30px}.d{padding:12px}dl{grid-template-columns:1fr;gap:0}dd{margin-bottom:8px}table{font-size:13px;min-width:520px}.three{display:flex;overflow-x:auto;scroll-snap-type:x mandatory}.three figure{flex:0 0 86%;scroll-snap-align:start}}"""
SCRIPT = """{const $=s=>[...document.querySelectorAll(s)],K='pick-1001c',out=document.getElementById('out'),btn=document.getElementById('copy'),ins=$('input');
const line=()=>{const a=[];for(let n=1;n<=7;n++){const r=document.querySelector('input[name=p'+n+']:checked'),t=document.getElementById('t'+n).value.trim();if(r||t)a.push((n==7?'whole':n)+' '+(r?r.value:'-')+(t?' ('+t+')':''))}return '1001c pick: '+(a.join(', ')||'none')};
const show=()=>{out.textContent=line()};
try{const s=JSON.parse(localStorage.getItem(K))||{};ins.forEach(i=>{if(i.id in s){if(i.type=='radio')i.checked=s[i.id];else i.value=s[i.id]}})}catch(_){}
document.addEventListener('input',()=>{show();try{localStorage.setItem(K,JSON.stringify(Object.fromEntries(ins.map(i=>[i.id,i.type=='radio'?i.checked:i.value]))))}catch(_){}});show();
btn.onclick=()=>{const ok=()=>{btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy my picks',1800)},sel=()=>{const r=document.createRange();r.selectNodeContents(out);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent='Now press Ctrl+C'};try{navigator.clipboard.writeText(line()).then(ok,sel)}catch(_){sel()}}}"""
lines = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in D["lines"])
fold = "".join(f"<h3>{e(b['title'])}</h3>" + "".join(f"<p>{e(t)}</p>" for t in b.get("text", ())) + (table(b["table"]) if "table" in b else "") + (f'<ul>{"".join(f"<li>{e(t)}</li>" for t in b["list"])}</ul>' if "list" in b else "") for b in D["fold"])
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>One machine, three ways</title>
<meta name="claude:search" content="Three 3D models of the same tracked piling rig side by side as A, B and C, without saying who made which. Pick the best one per picture, copy the picks, then open the fold for names, times, sizes and findings.">
<style>{STYLE}</style></head><body><header class="band top"><div class="in"><h1>One machine, three ways</h1><dl>{lines}</dl></div></header>
<main class="band"><div class="in"><p>{e(D["how"])}</p>{"".join(shot(n, *s) for n, s in enumerate(SHOTS, 1))}
<section class="d"><h2>As a whole</h2><p>Which of the three would you put in a customer's film?</p>{picks(7, "Your pick")}</section>
<details class="d"><summary>Open after picking: who made which, times, sizes, findings</summary>{fold}</details></div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT}</script></body></html>
"""
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(page)
