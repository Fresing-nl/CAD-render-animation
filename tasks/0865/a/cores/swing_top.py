"""How far a load swings on Calm / Lively ("at most 3 / 8 degrees", tasks/0803) for ordinary crane moves with smooth starts and ends."""
from _here import say
import math
import numpy as np
from fresing_render.core import swing as W
def go(R, deg, secs, gap, back, L, style, fps=25.0):
    t = np.arange(int((2 * secs + gap + 20) * fps)) / fps; S = lambda q: (lambda s: 3 * s * s - 2 * s ** 3)(np.clip(q, 0, 1))
    a = math.radians(deg) * (S(t / secs) - (S((t - secs - gap) / secs) if back else 0))
    d = W.shown(W.solve(np.column_stack([R * np.cos(a), R * np.sin(a), 0 * a + 40]), L, fps, W.STYLES[style]), W.STYLES[style])
    return math.degrees(np.arccos(np.clip(-d[:, 2], -1, 1)).max())
for style in W.STYLES:
    for R, deg, secs in ((30, 90, 10), (30, 90, 6), (30, 60, 4), (40, 90, 5), (5, 40, 3)):
        got = [(go(R, deg, secs, gap, back, L, style), L, gap, back) for L in (5.0, 10.0, 20.0, 30.0) for back in (False, True) for gap in ((0,) if not back else (0.5, 1.5, 2.5, 4.0))]
        m = max(got); one = max(q for q in got if not q[3])
        say(f"{style}: radius {R} m, {deg} deg in {secs} s: one slew {one[0]:.1f} deg (rope {one[1]:.0f} m), there and back {m[0]:.1f} deg (rope {m[1]:.0f} m, {m[2]} s between)")
