"""Workshop looks, family "walls" (task 0621a: stubs; 0621b makes them look real) – the walls: sandwich panels,
trapezoid and corrugated sheet, brick, painted blocks, precast concrete panels, timber boards, the panel liner, the
concrete plinth and the flashings.

One owner per file (0585 rules): only 0621b changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. A recipe draws on the faces' UVs in metres
and keeps to the time rule (≤ 1.3 x the plain colours – ``tasks/0621/look_sheet.py --time``); the shared pieces
(``T``, ``profile``, ``weather``, ``oil_canning``, ``far_fade``) are in ``maker_looks``. The prep's first recipes are on
the branch ``prep/0621-workshop-looks`` (``fresing_render/blender/maker_looks.py`` there).
"""

from __future__ import annotations

from .maker_looks import lin, powder  # noqa: F401  (lin: the recipes below and the ones to come)

# the stubs: plain paint in the look's colour (roughness per look)
ROUGH = {"sandwich": 0.38, "trapezoid": 0.35, "corrugated": 0.4, "brick": 0.85, "block": 0.7,
         "concrete_panel": 0.85, "concrete_plinth": 0.85, "timber": 0.8, "flashing": 0.35}


def stub(t, lk, c, p, age, rid=""):
    return powder(t, c, ROUGH.get(rid or lk.recipe, 0.5))


RECIPES = {rid: (lambda t, lk, c, p, age, rid=rid: stub(t, lk, c, p, age, rid)) for rid in ROUGH}
