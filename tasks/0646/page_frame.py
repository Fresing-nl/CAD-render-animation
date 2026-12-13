"""Task 0646 (copied from task 0597): the frame of the pick page (style, the Copy bar, pictures that open large). `make_page.py` fills it."""

import html

CSS = """
:root{color-scheme:light}html,body{background:#fff}
:root{--fg:#1c2330;--mut:#5b6573;--line:#d5dae1;--card:#f5f7fa;--acc:#479B29}
*{box-sizing:border-box}
body{margin:0;color:var(--fg);font:16px/1.5 system-ui,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:1100px;margin:0 auto;padding:16px 16px 120px}h1{font-size:1.5rem;line-height:1.25}
h2{margin-top:2.4rem;border-bottom:2px solid var(--acc);font-size:1.2rem}h3{font-size:1.02rem;margin:1.4rem 0 .3rem}
.card{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:12px;margin:12px 0}
.card ul,.card ol{margin:.3rem 0;padding-left:1.2rem}
.q{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:12px;margin:14px 0}
.q h3{margin:0 0 4px;font-size:1rem}.q .why{color:var(--mut);font-size:.92rem;margin:4px 0 8px}
.q label,.tick label{display:block;margin:4px 0;padding:4px 6px;border-radius:5px;cursor:pointer}
.q label:hover,.tick label:hover{background:#eaf3e6}.q input,.tick input{margin-right:8px;transform:scale(1.2)}
.star{color:var(--acc);font-weight:700}
.pics{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-start;margin:8px 0}
figure{margin:0;max-width:100%}
figure img,figure video{max-width:100%;height:auto;border:1px solid var(--line);display:block}
figure img{cursor:zoom-in}
figure.w{flex:1 1 100%}figure.h{flex:1 1 calc(50% - 10px);min-width:240px}figure.t{flex:1 1 calc(33% - 10px);min-width:200px}
figcaption,.d{font-size:.85rem;color:var(--mut)}
.tbl{overflow-x:auto;margin:8px 0}table{border-collapse:collapse;font-size:.9rem;min-width:560px}
th,td{border:1px solid var(--line);padding:4px 8px;text-align:left;vertical-align:top;overflow-wrap:normal}
th{background:var(--card)}td.n{text-align:right;white-space:nowrap}
.tick{border:1px solid var(--line);border-radius:8px;padding:6px 10px;margin:8px 0;background:var(--card)}
.tick .d{margin:0 0 4px 30px}
#notes{width:100%;min-height:3.2em;font:inherit;padding:6px;border:1px solid var(--line);border-radius:5px}
#bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid var(--acc);padding:8px 16px;display:flex;gap:10px;align-items:center;z-index:5}
#bar code{flex:1;min-width:0;font-size:.8rem;word-break:break-word;max-height:3.2em;overflow:auto}
#bar button{font:inherit;padding:6px 16px;cursor:pointer;background:var(--acc);color:#fff;border:0;border-radius:5px}
#big{position:fixed;inset:0;background:rgba(10,14,20,.92);display:none;z-index:9;overflow:auto;cursor:zoom-out;text-align:center}
#big img{max-width:none;margin:10px auto;display:block}#big.fit img{max-width:98vw;max-height:96vh}
#big p{color:#fff;font-size:.85rem;margin:4px}
.now{color:var(--mut)}.new{font-weight:600}
"""

JS = """
function line(){
  var t=[],q=[];
  document.querySelectorAll('.tick input').forEach(function(b){if(b.checked)t.push(b.value)});
  document.querySelectorAll('.q').forEach(function(d){var r=d.querySelector('input:checked');if(r)q.push(d.dataset.k+' '+r.value)});
  var n=document.getElementById('notes').value.trim().replace(/\\s+/g,' ');
  var s='0646 pick: tasks '+(t.length?t.join(','):'none')+'; '+q.join('; ')+(n?'; notes: '+n:'');
  document.getElementById('line').textContent=s;return s}
document.addEventListener('change',line);document.addEventListener('input',line);
document.getElementById('copy').addEventListener('click',function(){
  var s=line(),b=this;function ok(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy'},1500)}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s).then(ok,function(){fall(s);ok()})}else{fall(s);ok()}});
function fall(s){var a=document.createElement('textarea');a.value=s;document.body.appendChild(a);a.select();try{document.execCommand('copy')}catch(e){}a.remove()}
var big=document.getElementById('big'),bi=big.querySelector('img'),bp=big.querySelector('p');
document.querySelectorAll('figure img').forEach(function(i){i.addEventListener('click',function(){
  bi.src=i.dataset.full||i.src;bp.textContent=(i.alt||'')+' – click: real size / fit, Esc or click outside: close';big.className='fit';big.style.display='block'})});
bi.addEventListener('click',function(e){e.stopPropagation();big.className=big.className?'':'fit'});
big.addEventListener('click',function(){big.style.display='none';bi.removeAttribute('src')});
document.addEventListener('keydown',function(e){if(e.key==='Escape'){big.style.display='none'}});
line();
"""


def esc(s):
    return html.escape(str(s), quote=True)


def table(head, rows, cls=""):
    """An HTML table; a cell may be raw HTML (the caller escapes plain text with esc() where needed)."""
    out = ['<div class="tbl"><table%s><thead><tr>' % (' class="%s"' % cls if cls else "")]
    out += ["<th>%s</th>" % h for h in head]
    out.append("</tr></thead><tbody>")
    for r in rows:
        out.append("<tr>" + "".join("<td>%s</td>" % c for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def ul(items, ordered=False):
    tag = "ol" if ordered else "ul"
    return "<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % i for i in items), tag)


def fig(src, caption, cls="h", full=None, alt=None):
    a = esc(alt or caption)
    f = ' data-full="%s"' % esc(full) if full else ""
    return ('<figure class="%s"><img loading="lazy" src="%s"%s alt="%s"><figcaption>%s</figcaption></figure>'
            % (cls, esc(src), f, a, caption))


def video(src, caption, cls="w", poster=None):
    p = ' poster="%s"' % esc(poster) if poster else ""
    return ('<figure class="%s"><video controls muted loop playsinline preload="metadata"%s src="%s"></video>'
            '<figcaption>%s</figcaption></figure>' % (cls, p, esc(src), caption))


def pics(*figs):
    return '<div class="pics">%s</div>' % "".join(figs)


def tick(value, title, text, star=True, checked=None):
    c = star if checked is None else checked
    return ('<div class="tick"><label><input type="checkbox" value="%s"%s><b>%s</b>%s %s</label><div class="d">%s</div></div>'
            % (esc(value), " checked" if c else "", esc(value), ' <span class="star">★</span>' if star else "", title, text))


def question(key, title, why, options):
    """options: [(value, label, star)] – the starred one is ticked."""
    out = ['<div class="q" data-k="%s"><h3>%s</h3><div class="why">%s</div>' % (esc(key), title, why)]
    for value, label, star in options:
        out.append('<label><input type="radio" name="%s" value="%s"%s>%s%s</label>'
                   % (esc(key), esc(value), " checked" if star else "", label,
                      ' <span class="star">★ recommended</span>' if star else ""))
    out.append("</div>")
    return "".join(out)


def page(title, search, body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="claude:search" content="%s"><title>%s</title><style>%s</style></head><body><main>%s</main>'
            '<div id="big"><p></p><img alt=""></div>'
            '<div id="bar"><code id="line"></code><button id="copy" type="button">Copy</button></div>'
            '<script>%s</script></body></html>' % (esc(search), esc(title), CSS, body, JS))
