"""Task 0677: a picture retaken now (tools/guide_screens.py in the real app, Linux, xvfb) against the one in docs/img.
Usage: compare.py <folder of new pictures> [...]. Prints per picture: size old/new, share of pixels that differ by more
than 24 (of 255) where both overlap. 'same' = under 0.5 %, 'small' = under 3 %, else 'changed'."""
import sys, pathlib, subprocess, json
import numpy as np
def load(p):
    out = subprocess.run(['convert', str(p), '-alpha', 'off', 'rgb:-'], capture_output=True).stdout
    w, h = map(int, subprocess.run(['identify', '-format', '%w %h', str(p)], capture_output=True, text=True).stdout.split()[:2])
    return np.frombuffer(out, np.uint8).reshape(h, w, 3)
res = {}
for folder in sys.argv[1:]:
    for new in sorted(pathlib.Path(folder).glob('*.png')):
        old = pathlib.Path('docs/img') / new.name
        if not old.exists(): continue
        a, b = load(old), load(new)
        h, w = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1])
        d = (np.abs(a[:h, :w].astype(int) - b[:h, :w].astype(int)).max(axis=2) > 24).mean()
        verdict = 'same' if d < 0.005 and a.shape == b.shape else 'small' if d < 0.03 and abs(a.shape[0]-b.shape[0]) < 8 else 'changed'
        res[new.name] = dict(old=f'{a.shape[1]}x{a.shape[0]}', new=f'{b.shape[1]}x{b.shape[0]}', differ=round(float(d), 4), verdict=verdict)
        print(f"{verdict:8} {new.name:40} {res[new.name]['old']:>10} -> {res[new.name]['new']:>10}  {d:.1%}")
json.dump(res, open('tasks/0677/compare.json', 'w'), indent=1)
