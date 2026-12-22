"""Pick pages in the owner's form (22 Dec 2026): python3 tasks/pick_page/pick_page.py 0636 -> tasks/0636_page/index.html

A page's content is one file ``pNNNN.py`` beside this one (``PAGE`` = a dict, see p0636.py). Per choice: what you decide, how it
is today, then every option with what it is, for, against, "choose this if"; the lead's pick marked and ticked; one line of advice.
Nothing of the app reads this. Copy line: ``NNNN pick: key=value, key=value``; an option's value may itself hold "a=x, b=y" (raw)."""
import html
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSS = """
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#12171c);--ink:light-dark(#252e36,#e9edf0);--soft:light-dark(#55606a,#a9b4bd);--panel:light-dark(#f1f3f5,#1c242b);--line:light-dark(#ccd3d9,#36424c);--green:light-dark(#2f6a1b,#7ed65b);--fill:light-dark(#e8f4e2,#1d3117);--con:light-dark(#9a3b12,#f2a27c);--deep:#1a2027}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:20px}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif;overflow-x:clip;padding-bottom:150px}
.band{padding:clamp(24px,4vw,52px) max(5vw,16px)}.in{max-width:1120px;margin:auto}
h1{font-size:clamp(32px,5vw,48px);line-height:1.08;margin:0 0 14px;text-wrap:balance}h2{font-size:clamp(25px,3.4vw,33px);line-height:1.15;margin:0 0 10px;text-wrap:balance}h3{font-size:20px;line-height:1.25;margin:0}
p{margin:0 0 12px;max-width:72ch}a{color:inherit}img,video{display:block;max-width:100%;height:auto;border-radius:4px;background:#1a2027}
figure{margin:0}figcaption{font-size:14px;color:var(--soft);margin-top:6px}
.top{background:var(--deep);color:#e9edf0}.top .in{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:clamp(20px,4vw,48px);align-items:center}.top figcaption{color:#a9b4bd}
.know dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:18px 36px;margin:18px 0 0}.know dt{font-weight:700}.know dd{margin:2px 0 0;color:var(--soft)}
.q{border-top:1px solid var(--line)}.q .meta{font-size:15px;color:var(--soft);margin:0 0 6px}
.q .ask{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:4px 36px;margin-bottom:18px}.ask b{display:block}
.pics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,var(--w,420px)),1fr));gap:16px;margin:6px 0 20px;align-items:start}
.opt{display:block;border:2px solid var(--line);border-radius:8px;padding:16px 18px;margin:0 0 14px;cursor:pointer}
.opt:has(input:checked){border-color:var(--green);background:var(--fill)}
.opt .h{display:flex;gap:12px;align-items:flex-start;min-height:30px}.opt input{width:24px;height:24px;flex:none;margin:1px 0 0;accent-color:#479b29}
.rec{font-size:14px;font-weight:700;color:var(--green);white-space:nowrap;margin-left:auto;padding-top:3px}
.opt p{margin:8px 0 12px}.fa{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:10px 28px}
.fa h4{font-size:16px;margin:0 0 4px}.fa ul{margin:0;padding-left:20px}.fa li{margin:0 0 5px}.f h4{color:var(--green)}.a h4{color:var(--con)}
.if{margin:12px 0 0!important;font-size:16px}.adv{background:var(--panel);border-radius:8px;padding:14px 18px;margin:4px 0 0}.adv p{margin:0}
table{border-collapse:collapse;width:100%;margin:6px 0 20px;font-size:16px}th,td{text-align:left;vertical-align:top;padding:8px 12px 8px 0;border-bottom:1px solid var(--line)}
input:focus-visible,button:focus-visible{outline:3px solid #2a7fd0;outline-offset:3px}
#bar{position:fixed;inset:auto 0 0 0;background:var(--deep);color:#e9edf0;z-index:5;padding:10px max(16px,env(safe-area-inset-left,0px)) calc(10px + env(safe-area-inset-bottom,0px));border-top:3px solid #479b29}
#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:8px 10px;align-items:center}#out{font:14px/1.4 "IBM Plex Mono",ui-monospace,Consolas,monospace;max-height:2.8em;overflow:auto;overflow-wrap:anywhere;grid-column:1/-1}
#note{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:10px 12px;border:1px solid #55606a;border-radius:4px;background:#fff;color:#252e36;width:100%}
button{font:600 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 18px;border-radius:4px;border:1px solid #6b7782;background:transparent;color:inherit;cursor:pointer}#copy{background:#479b29;border-color:#479b29;color:#0c1408}
.done ul{padding-left:20px;margin:0}.done li{margin:0 0 6px;max-width:75ch}
@media(max-width:600px){.opt .h{flex-wrap:wrap}.opt .h h3{flex:1 1 70%}.rec{margin-left:36px;padding:0}#bar .in{grid-template-columns:1fr 1fr}#note{grid-column:1/-1}
thead{display:none}tr{display:grid;padding:10px 0;border-bottom:1px solid var(--line)}td{border:0;padding:3px 0}td::before{content:attr(data-l) ": ";font-weight:700}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""
JS = """{const $=(s,r=document)=>[...r.querySelectorAll(s)],N=@N@,K='pick-'+N,note=document.getElementById('note'),out=document.getElementById('out');
const ins=$('.opt input'),keys=[...new Set(ins.map(i=>i.name))],state=()=>({on:ins.filter(i=>i.checked).map(i=>i.id),note:note.value});
const line=()=>{const n=note.value.trim();return N+' pick: '+keys.map(k=>{const v=ins.find(i=>i.name===k&&i.checked)?.value||'-';return v.includes('=')?v:k+'='+v}).join(', ')+(n?' · note: '+n:'')};
const show=()=>{out.textContent=line()},save=()=>{show();try{localStorage.setItem(K,JSON.stringify(state()))}catch(_){}};
const load=s=>{if(!s||!Array.isArray(s.on))return;ins.forEach(i=>i.checked=s.on.includes(i.id));note.value=s.note||''};
document.addEventListener('input',save);document.addEventListener('change',save);
document.getElementById('reset').onclick=()=>{ins.forEach(i=>i.checked=i.defaultChecked);save()};
const btn=document.getElementById('copy');btn.onclick=()=>{const ok=()=>{btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy my picks',1800)};
const sel=()=>{const r=document.createRange();r.selectNodeContents(out);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent='Now press Ctrl+C'};
try{navigator.clipboard.writeText(line()).then(ok,sel)}catch(_){sel()}};
const start=d=>{let s=d;if(!s)try{s=JSON.parse(localStorage.getItem(K))}catch(_){}load(s);show()};
const h=window.claude?.hot;h?.snapshot?.(state);h?.ready?h.ready(start):start(h?.data)}"""


def make(nr: str) -> Path:
    from PIL import Image
    page, out = importlib.import_module("p" + nr).PAGE, HERE.parent / f"{nr}_page"

    def fig(f, cap, first=False):
        if f.endswith(".mp4"):          # a clip: its first picture is <name>_frame.png beside it
            poster = f[:-4] + "_frame.png"
            w, h = Image.open(out / "img" / poster).size
            return (f'<figure><video src="img/{f}" poster="img/{poster}" width="{w}" height="{h}" controls muted loop playsinline '
                    f'preload="metadata" aria-label="{html.escape(cap, True)}"></video><figcaption>{cap}</figcaption></figure>')
        w, h = Image.open(out / "img" / f).size
        return (f'<figure><img src="img/{f}" width="{w}" height="{h}" alt="{html.escape(cap, True)}"'
                f'{"" if first else " loading=lazy"}><figcaption>{cap}</figcaption></figure>')

    def pics(spec):
        return f'<div class="pics" style="--w:{spec[0]}px">' + "".join(fig(*p) for p in spec[1:]) + "</div>" if spec else ""

    def table(rows):
        head = "".join(f"<th>{c}</th>" for c in rows[0])
        body = "".join("<tr>" + "".join(f'<td data-l="{html.escape(l, True)}">{c}</td>' for l, c in zip(rows[0], r)) + "</tr>"
                       for r in rows[1:])
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    def ul(items):
        return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"

    def option(key, i, o):
        letter = "ABCDE"[i]
        star = '<span class="rec">★ I recommend this</span>' if o.get("star") else ""
        return (f'<label class="opt" for="{key}-{letter}"><span class="h"><input type="radio" name="{key}" id="{key}-{letter}" '
                f'value="{html.escape(o["value"], True)}"{" checked" if o.get("star") else ""}><h3>{letter} · {o["title"]}</h3>{star}</span>'
                f'<p>{o["what"]}</p><div class="fa"><div class="f"><h4>For</h4>{ul(o["for"])}</div>'
                f'<div class="a"><h4>Against</h4>{ul(o["against"])}</div></div><p class="if"><b>Choose this if</b> {o["if"]}</p></label>')

    n, qs = len(page["choices"]), []
    for i, c in enumerate(page["choices"], 1):
        assert sum(bool(o.get("star")) for o in c["options"]) == 1, c["key"]
        qs.append(f'<section class="band q" id="{c["key"]}-q"><div class="in"><p class="meta">Choice {i} of {n} · {c["weight"]}</p>'
                  f'<h2>{c["ask"]}</h2><div class="ask"><p><b>What you decide</b>{c["decide"]}</p><p><b>How it is today</b>{c["today"]}</p></div>'
                  + pics(c.get("pics")) + (table(c["table"]) if c.get("table") else "")
                  + "".join(option(c["key"], k, o) for k, o in enumerate(c["options"]))
                  + f'<div class="adv"><p><b>My advice:</b> {c["advice"]}</p></div></div></section>')
    extra = "".join(f'<section class="band q"><div class="in"><h2>{s["title"]}</h2>' + "".join(f"<p>{p}</p>" for p in s.get("text", []))
                    + pics(s.get("pics")) + (table(s["table"]) if s.get("table") else "") + "</div></section>" for s in page.get("before", []))
    words = "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in page["words"])
    doc = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{page["title"]}</title>'
           f'<meta name="claude:search" content="{html.escape(page["search"], True)}">'
           '<meta name="viewport" content="width=device-width,initial-scale=1">\n<link rel="stylesheet" href="https://fonts.googleapis.com/'
           'css2?family=IBM+Plex+Mono&family=IBM+Plex+Sans:wght@400;600;700&display=swap">'
           f'<style>{CSS}</style></head><body>\n<header class="band top"><div class="in"><div><h1>{page["title"]}</h1>'
           + "".join(f"<p>{p}</p>" for p in page["intro"]) + f'</div>{fig(*page["picture"], first=True)}</div></header>\n'
           f'<section class="band know"><div class="in"><h2>Words used on this page</h2><dl>{words}</dl></div></section>\n'
           + extra + "\n".join(qs) + f'\n<section class="band q done"><div class="in"><h2>Good to know</h2>{ul(page["good"])}</div></section>\n'
           '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything to add? '
           '(optional)" aria-label="Anything to add"><button id="reset" type="button">Back to ★</button><button id="copy" type="button">'
           f'Copy my picks</button></div></div>\n<script>{JS.replace("@N@", json.dumps(nr))}</script></body></html>\n')
    (out / "index.html").write_text(doc, encoding="utf-8")
    return out / "index.html"


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    for number in sys.argv[1:]:
        print(make(number))
