"""Workshop looks, family "floors" (task 0621a: stubs; 0621e makes them look real) – the floors and markings: concrete
and epoxy (0637's used-floor function and the workshop's wear map come with 0621e) and the painted lines.

One owner per file (0585 rules): only 0621e changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. A recipe draws on the faces' UVs in metres
and keeps to the time rule (≤ 1.3 x the plain colours – ``tasks/0621/look_sheet.py --time``); the shared pieces
(``T``, ``profile``, ``weather``, ``oil_canning``, ``far_fade``) are in ``maker_looks``. The prep's first recipes are on
the branch ``prep/0621-workshop-looks`` (``fresing_render/blender/maker_looks.py`` there).
"""

from __future__ import annotations

from .maker_looks import lin, powder  # noqa: F401  (lin: the recipes below and the ones to come)

# the stubs: plain paint in the look's colour (roughness per look)
ROUGH = {"floor": 0.5, "marking": 0.5}


def stub(t, lk, c, p, age, rid=""):
    return powder(t, c, ROUGH.get(rid or lk.recipe, 0.5))


RECIPES = {rid: (lambda t, lk, c, p, age, rid=rid: stub(t, lk, c, p, age, rid)) for rid in ROUGH}
