"""The page of ``truck_body_sheet.py``'s pictures for the owner's OK (task 0883h): a tick, a remark and one line to copy.

    python3 tools/truck_body_page.py tasks/0883_page/h 0883h "Truck bodies: open and tipping"
"""
import html
import json
import os
import sys

STYLE = """:root{color-scheme:light dark;--bg:light-dark(#fff,#12171c);--ink:light-dark(#252e36,#e9edf0);--soft:light-dark(#55606a,#a9b4bd);--line:light-dark(#ccd3d9,#36424c);--green:light-dark(#2f6a1b,#7ed65b)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:16px}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "IBM Plex Sans",system-ui,"Segoe UI",Arial,sans-serif;padding-bottom:190px;overflow-x:clip}
.in{max-width:1500px;margin:auto;padding:0 max(3vw,16px)}header{background:#1a2027;color:#e9edf0;padding:28px 0;margin-bottom:26px}h1{font-size:36px;line-height:1.1;margin:0 0 10px}h2{font-size:26px;margin:0}p{margin:0 0 10px;max-width:75ch}
img{display:block;width:100%;height:auto;border-radius:4px;background:#1a2027}figure{margin:0}figcaption{font-size:15px;color:var(--soft);margin-top:4px}
.all{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:16px;margin-bottom:40px}.all a{color:inherit;text-decoration:none;font-weight:600}
p a{color:light-dark(#1f5f99,#8cc4f5)}section{border-top:2px solid var(--line);padding:22px 0 30px}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,440px),1fr));gap:14px;margin:8px 0 14px}
label{display:flex;gap:14px;align-items:center;cursor:pointer;min-height:44px}input[type=checkbox]{width:28px;height:28px;flex:none;accent-color:#479b29}section:has(:checked) h2{color:var(--green)}
input[type=text]{font:16px "IBM Plex Sans",system-ui,sans-serif;padding:10px 12px;border:1px solid #55606a;border-radius:4px;background:#fff;color:#252e36;width:100%;min-height:44px}
:focus-visible{outline:3px solid #2a7fd0;outline-offset:3px}#bar{position:fixed;inset:auto 0 0 0;background:#1a2027;color:#e9edf0;padding:10px 0;border-top:3px solid #479b29}#bar .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 10px}
#out{font:14px/1.4 "IBM Plex Mono",ui-monospace,Consolas,monospace;max-height:2.8em;overflow:auto;overflow-wrap:anywhere;grid-column:1/-1}button{font:600 16px "IBM Plex Sans",system-ui,sans-serif;min-height:44px;padding:0 20px;border-radius:4px;border:0;background:#479b29;color:#0c1408;cursor:pointer}"""
SCRIPT = """{const N=__TASK__,$=s=>[...document.querySelectorAll(s)],out=document.getElementById('out'),btn=document.getElementById('copy'),all=$('input'),K='ok-'+N;
const line=()=>{const t=$('section input[type=checkbox]'),ok=t.filter(i=>i.checked).map(i=>i.value),say=$('section input[type=text]').filter(i=>i.value.trim()).map(i=>i.dataset.n+': '+i.value.trim()),n=document.getElementById('note').value.trim();
return N+' OK: '+(ok.length==t.length?'all':ok.join(', ')||'none')+(say.length?' · '+say.join(' · '):'')+(n?' · note: '+n:'')};
const show=()=>out.textContent=line();try{const s=JSON.parse(localStorage.getItem(K));if(s&&s.length==all.length)all.forEach((i,k)=>i.type=='checkbox'?i.checked=s[k]:i.value=s[k])}catch(_){}
document.addEventListener('input',()=>{show();try{localStorage.setItem(K,JSON.stringify(all.map(i=>i.type=='checkbox'?i.checked:i.value)))}catch(_){}});show();
document.getElementById('every').onclick=()=>{$('section input[type=checkbox]').forEach(i=>i.checked=true);document.dispatchEvent(new Event('input'))};
btn.onclick=()=>{const sel=()=>{const r=document.createRange();r.selectNodeContents(out);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent='Now press Ctrl+C'};
try{navigator.clipboard.writeText(line()).then(()=>{btn.textContent='Copied';setTimeout(()=>btn.textContent='Copy my answer',1800)},sel)}catch(_){sel()}}}"""


def page(items, task, title, intro):
    e = html.escape
    pic = lambda f, cap: f'<figure><img src="img/{e(f)}.jpg" loading="lazy" alt="{e(cap)}"><figcaption>{e(cap)}</figcaption></figure>'     # noqa: E731
    real = lambda b: "".join(f' <a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>' + (" ·" if k < len(b["links"]) - 1 else "") for k, (u, t) in enumerate(b.get("links", ())))     # noqa: E731
    top = "".join(f'<a href="#{e(b["id"])}"><img src="img/{e(b["pics"][0][0])}.jpg" alt="">{n} · {e(b["title"])}</a>' for n, b in enumerate(items, 1))
    each = "".join(f'<section id="{e(b["id"])}"><label for="t{n}"><input type="checkbox" id="t{n}" value="{n}"><h2>{n} · {e(b["title"])}</h2></label><p>{e(b["text"])}{real(b)}</p><div class="g">'
                   + "".join(pic(*q) for q in b["pics"]) + f'</div><input type="text" id="r{n}" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>' for n, b in enumerate(items, 1))
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="claude:search" content="Pictures of vehicle bodies, closed, open and in grey. Tick the ones that are right, write a remark, copy one line.">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}</style></head><body><header><div class="in"><h1>{e(title)}</h1><p>{e(intro)}</p></div></header><main class="in"><div class="all">{top}</div>{each}</main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else"><span><button id="every" type="button">Tick all</button> <button id="copy" type="button">Copy my answer</button></span></div></div>'
            f'<script>{SCRIPT.replace("__TASK__", json.dumps(task))}</script></body></html>\n')


if __name__ == "__main__":
    folder, task, title = sys.argv[1:4]
    items = json.load(open(os.path.join(folder, "page.json"), encoding="utf-8"))
    missing = [q[0] for b in items for q in b["pics"] if not os.path.isfile(os.path.join(folder, "img", q[0] + ".jpg"))]
    if missing:
        raise SystemExit("No picture yet: " + ", ".join(missing))
    intro = ("Tick what is right; write a remark where something should change. Then press Copy my answer and paste the line in the chat. The coloured pictures and “Grey, Close-up” show the most detailed level, "
             "“Grey, Normal” the one for the middle distance. " + (sys.argv[4] if len(sys.argv) > 4 else "The cabs are the present ones: the new cabs come with another task."))
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(page(items, task, title, intro))
