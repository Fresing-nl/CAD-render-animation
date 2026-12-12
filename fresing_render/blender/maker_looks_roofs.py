"""Workshop looks, family "roofs" (task 0621a: stubs; 0621c makes them look real) – the roofs: trapezoid and corrugated
sheet on a roof, roof sandwich panels (the trapezoid recipe), bitumen, corrugated fibre cement, the liners seen from
inside, the opal roof lights and the gutters.

One owner per file (0585 rules): only 0621c changes this module. ``RECIPES`` = {recipe id: f(t, look, colour, numbers,
age) -> shader socket}; ``maker_looks.recipes()`` gathers the four families. A recipe draws on the faces' UVs in metres
and keeps to the time rule (≤ 1.3 x the plain colours – ``tasks/0621/look_sheet.py --time``); the shared pieces
(``T``, ``profile``, ``weather``, ``oil_canning``, ``far_fade``) are in ``maker_looks``. The prep's first recipes are on
the branch ``prep/0621-workshop-looks`` (``fresing_render/blender/maker_looks.py`` there).
"""

from __future__ import annotations

from .maker_looks import lin, powder  # noqa: F401  (lin: the recipes below and the ones to come)

# the stubs: plain paint in the look's colour (roughness per look)
ROUGH = {"roof_trapezoid": 0.35, "roof_corrugated": 0.4, "bitumen": 0.85,
         "fibre_cement": 0.9, "roof_liner": 0.45, "gutter": 0.38}


def stub(t, lk, c, p, age, rid=""):
    return powder(t, c, ROUGH.get(rid or lk.recipe, 0.5))


def r_rooflight(t, lk, c, p, age):
    """Opal polycarbonate: light and milky from inside, lets daylight in (shadow and diffuse rays pass, tinted) – kept
    real from the start: the plain baseline lets the same light in (DESIGN §5)."""
    u, _v, _ = t.uv()
    ribs = t.m("MULTIPLY", t.m("SINE", t.m("MULTIPLY", u, 6.2832 / p.get("pitch", 0.25))), 0.01)
    milky = t.n("ShaderNodeBsdfTranslucent", Color=lin((0.85, 0.86, 0.82))).outputs[0]
    surf = t.bsdf(lin((0.78, 0.79, 0.76)), 0.3, 0.0, t.bump(ribs))
    mixed = t.mix_shader(0.5, surf, milky)
    clear = t.n("ShaderNodeBsdfTransparent", Color=lin((0.62, 0.63, 0.60))).outputs[0]
    ls = t.n("ShaderNodeLightPath")
    through = t.m("MAXIMUM", ls.outputs["Is Shadow Ray"], ls.outputs["Is Diffuse Ray"])
    return t.mix_shader(through, mixed, clear)


RECIPES = {rid: (lambda t, lk, c, p, age, rid=rid: stub(t, lk, c, p, age, rid)) for rid in ROUGH}
RECIPES.update({"rooflight": r_rooflight})
