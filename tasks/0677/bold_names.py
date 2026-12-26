"""Task 0677 item 1 (automatic part): every **bold** name in the guide that looks like a button, setting, menu or
panel name, looked up in the app's source strings (fresing_render/**/*.py, .json, .toml). A name found nowhere is a
candidate for "the app says it differently now" – read by hand before it becomes a fix row. Repo root."""
import re, pathlib, json, collections
src = []
for p in pathlib.Path('fresing_render').rglob('*'):
    if p.suffix in ('.py', '.json', '.toml', '.txt') and p.is_file():
        try: src.append(p.read_text(encoding='utf-8'))
        except Exception: pass
SRC = '\n'.join(src)
LOW = SRC.lower().replace('\\u2026', '…')
def norm(s): return re.sub(r'\s+', ' ', s.replace('...', '…')).strip()
out = collections.OrderedDict()
for f in sorted(pathlib.Path('docs/guide').rglob('*.md')):
    if f.name == 'README.md': continue
    miss = []
    for i, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
        for m in re.finditer(r'\*\*([^*]{2,60}?)\*\*', line):
            t = norm(m.group(1)).rstrip(':.')
            if not t or re.fullmatch(r'[\d\s.,%–-]+', t): continue
            if len(t.split()) > 7: continue
            parts = [x.strip() for x in re.split(r'\s*[>›]\s*', t) if x.strip()]
            bad = [x for x in parts if x.lower().rstrip('…').strip() not in LOW]
            if bad: miss.append((i, t, bad))
    out[str(f.relative_to('docs/guide'))] = miss
json.dump(out, open('tasks/0677/bold_names.json', 'w'), indent=0, ensure_ascii=False)
tot = sum(len(v) for v in out.values())
print(tot, 'bold names not found in the app source')
for k, v in out.items():
    if v: print(f'{len(v):4} {k}')
