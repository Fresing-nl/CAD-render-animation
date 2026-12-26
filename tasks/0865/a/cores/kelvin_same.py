"""0804's DIVERGENT_FROM read by both files: core/wake.kelvin against core/vessel_work.kelvin below Froude 0.45, and the shader's twin line."""
from _here import say, ROOT
import inspect
import numpy as np
from fresing_render.core import wake as W, vessel_work as V, vessel_kinds as vk
say(inspect.signature(V.kelvin), "DIVERGENT_FROM", V.DIVERGENT_FROM)
x, y = np.meshgrid(np.linspace(1, 300, 600), np.linspace(-110, 110, 441))
for k in vk.KINDS:
    h = W.Hull(length=k.lwl, hb=k.bwl / 2); worst = []
    for kn in (3.0, 6.0, 9.0, 12.0):
        U = kn * 0.514444
        if h.froude(U) > .45: continue
        a = W.kelvin(x, y, U, h); b = V.kelvin(x, y, kn) if "knots" in inspect.signature(V.kelvin).parameters else V.kelvin(x, y, U)
        worst.append((kn, float(np.abs(a - b).max().round(5)), float(np.abs(b).max().round(3))))
    say(k.key, "(knots, apart m, highest m)", worst)
