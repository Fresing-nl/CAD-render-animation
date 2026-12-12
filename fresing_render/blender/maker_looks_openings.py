"""Workshop looks, family "openings" (task 0621a: stubs; 0621d makes them look real) – the openings, columns and lamps:
steel doors, roller door slats, sectional panels, powder-coated frames, glass, galvanised hardware and plates, the
lamps' glow.

One owner per file (0585 rules): only 0621d changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. A recipe draws on the faces' UVs in metres
and keeps to the time rule (≤ 1.3 x the plain colours – ``tasks/0621/look_sheet.py --time``); the shared pieces
(``T``, ``profile``, ``weather``, ``oil_canning``, ``far_fade``) are in ``maker_looks``. The prep's first recipes are on
the branch ``prep/0621-workshop-looks`` (``fresing_render/blender/maker_looks.py`` there).
"""

from __future__ import annotations

from .maker_looks import lin, powder  # noqa: F401  (lin: the recipes below and the ones to come)

# the stubs: plain paint in the look's colour (roughness per look)
ROUGH = {"door_steel": 0.4, "roller": 0.35, "sectional": 0.45, "powder": 0.38, "galvanised": 0.4}


def stub(t, lk, c, p, age, rid=""):
    return powder(t, c, ROUGH.get(rid or lk.recipe, 0.5))


def r_glass(t, lk, c, p, age, opal=False):
    """Glazing: reflects, shows what is behind it; shadow rays pass (daylight comes in) with a faint green."""
    g = t.bsdf(lin((0.9, 0.95, 0.92)), 0.35 if opal else 0.0, 0.0, None, Transmission_Weight=1.0, IOR=1.52)
    clear = t.n("ShaderNodeBsdfTransparent", Color=lin((0.82, 0.88, 0.85))).outputs[0]
    ls = t.n("ShaderNodeLightPath")
    return t.mix_shader(ls.outputs["Is Shadow Ray"], g, clear)


def r_glass_opal(t, lk, c, p, age):
    return r_glass(t, lk, c, p, age, opal=True)


def r_glow(t, lk, c, p, age):
    """The lamps' glow: bright, lights nothing (``maker_looks.NO_SAMPLING``; 0620's lamps light the room)."""
    return t.n("ShaderNodeEmission", Color=lin((1.0, 0.96, 0.9)), Strength=12.0).outputs[0]


RECIPES = {rid: (lambda t, lk, c, p, age, rid=rid: stub(t, lk, c, p, age, rid)) for rid in ROUGH}
RECIPES.update({"glass": r_glass, "glass_opal": r_glass_opal, "glow": r_glow})
