"""Task 0677 item 4: 30 questions a user would type (sales, engineer, animator) against the guide's own search.
Prints the top 3 hits; 'want' = the anchors that answer it (my reading of the guide). Venv Python, repo root."""
import sys, json
sys.path.insert(0, 'tools'); sys.path.insert(0, '.')
import build_guide
from fresing_render.core import guide_search as GS
_t, body = build_guide.body_html(build_guide.read_source())
entries, _ = build_guide.index_entries(body)
title = {e['id']: e.get('t', '') for e in entries if 'id' in e}
Q = json.load(open('tasks/0677/questions.json'))
known = {q for q, _ in json.load(open('tests/data/guide_questions.json'))}
s = GS.Search(entries)
rows = []
for role, q, want in Q:
    hits = [r.id for r in s.find(q, 10)]
    rank = next((i + 1 for i, h in enumerate(hits) if h in want), None)
    rows.append(dict(role=role, q=q, want=want, top3=[(h, title.get(h, '')) for h in hits[:3]], rank=rank,
                     in_tests=q in known))
    bad = [w for w in want if w not in title]
    if bad: print('unknown anchor', bad)
json.dump(rows, open('tasks/0677/search_results.json', 'w'), indent=1)
for r in rows:
    m = 'top1' if r['rank'] == 1 else f"#{r['rank']}" if r['rank'] else 'MISS'
    print(f"{m:5} {r['role'][:3]} {r['q']!r:42} -> " + ' | '.join(f"{h} ({t[:28]})" for h, t in r['top3']))
print(sum(r['rank'] == 1 for r in rows), 'top hit,', sum(bool(r['rank']) and r['rank'] <= 3 for r in rows), 'in top 3 of', len(rows))
