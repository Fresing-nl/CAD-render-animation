"""Task 0677: every picture the guide uses – the commit that last changed it, the app version then, and which
look changes (Light/Dark 0549, colours 0477a/0481a, header 0519/0553b/0564) came after it. Run from the repo root."""
import re, subprocess, pathlib, json, sys
root = pathlib.Path('.')
files = sorted(root.glob('docs/guide/**/*.md'))
use = {}
for f in files:
    if f.name == 'README.md': continue
    for m in re.finditer(r'\]\((img/[^)\s]+)\)|src="(img/[^"]+)"', f.read_text()):
        p = m.group(1) or m.group(2)
        use.setdefault(p, []).append(str(f.relative_to('docs/guide')))
def ver_at(c):
    t = subprocess.run(['git','show',f'{c}:fresing_render/__init__.py'],capture_output=True,text=True).stdout
    m = re.search(r'__version__ = "([^"]+)"', t); return m.group(1) if m else '?'
def first_ver(text):
    # the version a CHANGELOG heading of a task first names
    pass
cl = open('CHANGELOG.md').read()
def ver_of_task(t):
    m = [h for h in re.findall(r'^## (\S+) – [^\n]*', cl, re.M)]
    hs = re.findall(r'^## (\S+) – ([^\n]*)', cl, re.M)
    vs = [v for v,h in hs if re.search(r'\b(task|tasks)?[^)]*\b'+t+r'\b', h)]
    return min(vs, key=lambda v: tuple(map(int,v.split('.')))) if vs else None
LOOK = {t: ver_of_task(t) for t in ['0477a','0481a','0549a','0549','0519','0553b','0564']}
def key(v): return tuple(map(int, v.split('.'))) if v and v[0].isdigit() else (0,)
rows = []
for p, where in sorted(use.items()):
    path = 'docs/' + p
    if not pathlib.Path(path).exists():
        rows.append(dict(pic=p, where=where, missing=True)); continue
    log = subprocess.run(['git','log','-1','--format=%h %cs %s','--',path],capture_output=True,text=True).stdout.strip()
    c = log.split()[0] if log else ''
    v = ver_at(c) if c else '?'
    after = [t for t,lv in LOOK.items() if lv and key(lv) > key(v)]
    rows.append(dict(pic=p, where=where, commit=log[:90], version=v, looks_after=after))
used = set('docs/'+p for p in use)
unused = sorted(str(x) for x in root.glob('docs/img/**/*') if x.is_file() and str(x) not in used)
json.dump(dict(look_versions=LOOK, rows=rows, unused=unused), open('tasks/0677/pictures.json','w'), indent=1)
print('look versions', LOOK)
print(len(rows), 'pictures used,', sum(1 for r in rows if r.get('missing')), 'missing,', len(unused), 'in docs/img not used')
