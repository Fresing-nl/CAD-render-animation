"""One shared patch of sea. Run from the repository with PYTHONPATH=. after checkout of either revision.
The app has one carrier. Call the actual core once per hull and draw their combined field on the CPU.
"""
from collections import Counter
import sys
import time
import numpy as np
from fresing_render.core import sea, wake as W

H = W.Hull(9, 1.4)
clock = time.perf_counter
times = Counter()


def timed(name, fn):
    def call(*args, **kw):
        start = clock()
        value = fn(*args, **kw)
        times[name] += clock() - start
        return value
    return call


def frame(boats):
    start = clock()
    y, x = np.mgrid[-100:100:200j, -180:60:320j]
    z = sea.height(x, y, 4., [(0.01, np.cos(a), np.sin(a), a, a) for a in range(1, 7)])
    white = np.zeros_like(z)
    times['mesh'] = clock() - start
    for p in boats:
        f = W.fields(p, x, y, 4., H)
        z += f['kelvin'] + f['bow'] + f['trough']
        np.maximum(white, f['foam'] + f['outer'], out=white)
    draw = clock()
    a, b = np.gradient(z)
    grey = np.clip(90 - 170 * a + 145 * b + 135 * white, 0, 255).astype('uint8')
    times['draw'] = clock() - draw
    times['total'] = clock() - start
    return z, grey


if __name__ == '__main__':
    if 'reference' in sys.argv:
        # Keep the new wave model and turn off the shortcuts. The old stop
        # cannot serve as a height reference because it erased every crest.
        W._patch = W.of_reading
        W.release._mesh_window = lambda x, y: None
    if hasattr(W, 'release'):
        W.release.height = timed('waves', W.release.height)
    for name in ('kelvin', 'bow', 'trough'):
        setattr(W, name, timed('waves', getattr(W, name)))
    W.Passages.read = timed('read', W.Passages.read)
    for count in (1, 3, 8):
        t, kn = ([0., 2., 3.5, 15.], [26., 26., 0., 0.]) if 'stop' in sys.argv else ([0, 8], [26, 26])
        boats = [W.passages(W.ahead(t, kn, y=(i - (count-1)/2)*21), H, always_map=True)
                 for i in range(count)]
        if 'reference' in sys.argv:
            for boat in boats:
                boat.straight = None
        rows = []
        for j in range(8):
            times.clear()
            z, grey = frame(boats)
            times['foam+combine'] = times['total'] - sum(times[k] for k in ('read', 'mesh', 'waves', 'draw'))
            if j:
                rows.append(dict(times))
        print(count, {k: round(1000*np.median([r[k] for r in rows]), 2) for k in times}, flush=True)
        if len(sys.argv) > 1:
            np.save(sys.argv[1] + str(count), z)
