"""Task 0677 item 3: function entries vs guide anchors, both ways. Run from the repo root with the venv's Python."""
import sys, re, collections
sys.path.insert(0, '.')
from fresing_render.core import functions as F, guide_source
repo = F.read_repo('.')
print('precheck problems:', F.problems(**repo) if isinstance(repo, dict) else F.problems(repo))
text = guide_source.text('.')
anchors = F.guide_anchors(text)
named = collections.Counter()
for f in F.FUNCTIONS.values():
    a = getattr(f, 'anchor', None) or getattr(f, 'guide', None)
    if a: named[a] += 1
unlinked = [a for a in anchors if a not in named]
print(len(anchors), 'anchors in the guide;', len(named), 'anchors named by functions;', len(unlinked), 'anchors no function names')
for a in unlinked: print('  ', a)
