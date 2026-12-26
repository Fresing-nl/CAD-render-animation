"""Workshop looks, family "steel" (task 0624a) – the mezzanine's deck and its stair treads.

The owner's answer Q3 (14 Dec 2026): the deck and the treads are **galvanised chequer plate** – a "duett" pattern of
raised bars, each about 26 mm long, turned 90° from its neighbours, on a ~30 mm pitch (the usual tread plate of
industrial platforms), a few tenths of a millimetre high. Drawn on the faces' UVs (metres, ``core/workshop.py``) as a
bump; far away the bars fade into the plate's spangled grey (``far_fade``), so a deck seen across a hall is not a moiré.
With age the grooves between the bars hold dirt and the bars' tops are worn brighter.

The roof steel and the handrails are plain powder paint (``powder`` of the openings family: RAL 7035 / RAL 1023);
the deck's underside is 0621's ``deck_liner``. One owner: only 0624's tasks change this file.
"""

from __future__ import annotations

from .maker_looks import far_fade, lin

BAR_LONG = 0.30          # a bar's straight part, half of it, in pitches (its ends are round)
BAR_HALF = 0.11          # half a bar's width, in pitches
HEIGHT = 0.0015          # how high a bar stands (m) – the bump's height


def bars(t, pitch: float):
    """0 … 1: 1 on a bar of the chequer pattern (UV in metres)."""
    u, v, _ = t.uv()
    su, sv = t.m("DIVIDE", u, pitch), t.m("DIVIDE", v, pitch)
    iu, iv = t.m("FLOOR", su), t.m("FLOOR", sv)
    chk = t.m("FLOORED_MODULO", t.m("ADD", iu, iv), 2.0)             # 0 / 1 – every other cell turned 90°
    fu = t.m("SUBTRACT", t.m("SUBTRACT", su, iu), 0.5)                # -0.5 … 0.5 in the cell
    fv = t.m("SUBTRACT", t.m("SUBTRACT", sv, iv), 0.5)
    a = t.m("MULTIPLY", t.m("ADD", fu, fv), 0.7071)                  # along one diagonal …
    b = t.m("MULTIPLY", t.m("SUBTRACT", fu, fv), 0.7071)             # … and the other
    along = t.m("ADD", a, t.m("MULTIPLY", chk, t.m("SUBTRACT", b, a)))
    across = t.m("ADD", b, t.m("MULTIPLY", chk, t.m("SUBTRACT", a, b)))
    da = t.m("MAXIMUM", t.m("SUBTRACT", t.m("ABSOLUTE", along), BAR_LONG), 0.0)
    d = t.m("SQRT", t.m("ADD", t.m("MULTIPLY", da, da), t.m("MULTIPLY", across, across)))
    return t.rng(d, BAR_HALF - 0.03, BAR_HALF + 0.01, 1.0, 0.0, smooth=True)


def r_chequer(t, lk, c, p, age):
    """Galvanised chequer plate: a spangled grey (as 0621's galvanised hardware), the raised bars as a bump that fades
    out far away, dirt in the grooves and worn bright bar tops with age."""
    pitch = float(p.get("pitch", 0.03))
    o = t.obj()
    bar = bars(t, pitch)
    far = far_fade(t, pitch)
    near = t.m("SUBTRACT", 1.0, far)
    sp = t.noise(o, 28.0, 1.0, 0.4)                                   # the spangle
    big = t.noise(o, 1.2, 2.0, 0.55)                                  # dull patches
    dull = t.rng(big, 0.4, 0.75, 0.0, min(1.0, 0.25 + 0.6 * age))
    col = t.scale_col(lin((0.60, 0.62, 0.63)), t.rng(sp, 0.3, 0.7, 0.88, 1.05))
    col = t.mix(t.m("MULTIPLY", dull, 0.6), col, lin((0.55, 0.56, 0.55)))
    groove = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, bar), near)          # the plate between the bars, seen close
    if age > 0:
        col = t.mix(t.m("MULTIPLY", groove, 0.45 * age), col, lin((0.28, 0.27, 0.25)))     # dirt in the grooves
        col = t.mix(t.m("MULTIPLY", t.m("MULTIPLY", bar, near), 0.3 * age), col, lin((0.74, 0.75, 0.76)))  # worn tops
    rough = t.m("ADD", t.rng(sp, 0.0, 1.0, 0.28, 0.42), t.m("MULTIPLY", dull, 0.25))
    rough = t.m("ADD", rough, t.m("MULTIPLY", groove, 0.15 * max(age, 0.2)))
    normal = t.bump(t.m("MULTIPLY", bar, HEIGHT), near, 1.0)
    return t.bsdf(col, rough, 1.0, normal, Metallic=t.m("SUBTRACT", 1.0, t.m("MULTIPLY", dull, 0.35)))


RECIPES = {"chequer": r_chequer}
