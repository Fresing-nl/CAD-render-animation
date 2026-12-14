"""Task 0646: the short rows of the Spec light pattern (no Blender; proto.py imports them)."""
import math
import random

import numpy as np

from fresing_render.core import sea as sea_core


def short_rows(spec, n=40, seed=646, lam=(0.3, 2.0)):
    """Rows shorter than the Spec's own (its spectrum's tail, short waves run every way): what makes the fine net.
    Each row's length is drawn at random inside its band, so no two rows line up into a lattice."""
    rng = random.Random(seed)
    toward = math.radians(spec.toward)
    edges = np.geomspace(2 * math.pi / lam[1], 2 * math.pi / lam[0], n + 1)
    rows = []
    for i in range(n):
        k = float(np.exp(rng.uniform(math.log(edges[i]), math.log(edges[i + 1]))))
        w = sea_core.omega_of(k)
        dw = sea_core.omega_of(edges[i + 1]) - sea_core.omega_of(edges[i])
        S = float(sea_core.jonswap(w, max(spec.hs, 0.05), spec.tp, spec.gamma))
        a = math.sqrt(2.0 * S * dw)
        ang = toward + rng.gauss(0.0, 1.1)
        rows.append((a, math.cos(ang), math.sin(ang), float(k), rng.uniform(0, 2 * math.pi), float(w)))
    return rows
