"""Wear and dirt over a machine's looks (task 0908b, by the rule of 0921): the six numbers of ``core/vehicles/wear.py``, read from the object, also through an instance.

The clean surface and the worn one stand in one Mix Shader whose factor is 0 or 1: with all numbers at 0 Cycles never works the worn half out."""
from __future__ import annotations

from ..core.vehicles import looks

IRON = ("castiron", "ironwear", "forged", "chain", "steel", "greased", "zinc", "worn")
PAINT = (*looks.COLOURED, "blackpaint", "greypaint", "blackweld", "undergrey", "greyweld", "chassis", "wheelpaint")
SOFT = ("plastic", "hose", "solid_rubber", "rubber", "seal")
KEYS = (*PAINT, *IRON, *SOFT)
SCUFFED = {"bodywear": .60, "ironwear": .62, "chain": .40, "castiron": .10}
MUD, DUST, BARE, OIL = (.165, .118, .075), (.36, .315, .25), (.36, .35, .34), (.018, .015, .011)


def over(b, key, clean, col, rough, metal, coat, coat_normal=None, normal=None):
    """The shader ``clean`` of the look ``key`` with its worn twin behind it; the rest = what the clean one is made of."""
    from .vehicles import _mix, _rest
    W = {n: b.attr("INSTANCER", "fr_w_" + n) for n in ("paint", "rust", "fade", "dirt", "dust", "grease")}
    most = 0.0
    for q in W.values():
        most = b.m("MAXIMUM", most, q)
    rest = _rest(b)

    def noise(scale, detail=4.0, rough_=.6, vec=rest):
        nd = b.new("ShaderNodeTexNoise")
        for k, v in (("Vector", vec), ("Scale", scale), ("Detail", detail), ("Roughness", rough_)):
            b.put(nd.inputs[k], v)
        return b.step(nd.outputs[0], .25, .75)

    def past(x, at, soft):
        """0 below ``at``, 1 above ``at`` + ``soft``; ``at`` may be a socket."""
        return b.m("DIVIDE", b.m("SUBTRACT", x, at), soft, clamp=True)
    geo = b.new("ShaderNodeNewGeometry")
    wide, fine = noise(2.3, 5.0, .65), noise(38.0, 5.0, .7)
    x, y, z = b.split(rest)
    up = b.step(b.split(geo.outputs["Normal"])[2], .15, .95)
    p, r = W["paint"], W["rust"]
    c, ro, me, co = col, rough, metal, coat
    if key not in SOFT:
        bev = b.new("ShaderNodeBevel", samples=4)
        bev.inputs["Radius"].default_value = .007
        edge = b.step(b.m("SUBTRACT", 1.0, b.v("DOT_PRODUCT", bev.outputs[0], geo.outputs["Normal"])), .015, .16)
        scuffed = SCUFFED.get(key, 0.0)
        if key in PAINT:                                               # chalky and paler
            # a coat that has been out: broad clouds, thin runs of rain, rubbed duller where hands and hoses go – full at a tenth, so "nearly new" has it
            used = b.m("MULTIPLY", most, 7.0, clamp=True)
            tone = b.m("ADD", b.m("MULTIPLY", noise(1.3, 4.0, .62), .68), b.m("MULTIPLY", noise(3.4, 5.0, .7, b.v("MULTIPLY", rest, (6.0, 6.0, .55))), .32))
            spots = past(noise(11.0, 6.0, .72), .56, .30)
            shade = b.m("SUBTRACT", 1.03, b.m("MULTIPLY", b.m("ADD", b.m("MULTIPLY", tone, .30), b.m("MULTIPLY", spots, .07)), used))
            col = b.v("SCALE", col, scale=shade)
            rough = b.m("ADD", rough, b.m("MULTIPLY", used, b.m("ADD", b.m("MULTIPLY", tone, .10), b.m("MULTIPLY", spots, .12))))
            coat = b.m("MULTIPLY", coat, b.m("SUBTRACT", 1.0, b.m("MULTIPLY", used, b.m("ADD", .08, b.m("MULTIPLY", spots, .45)))))
            c, ro, co = col, rough, coat
            pale = _mix(b, .35, col, (.62, .58, .50) if key in looks.COLOURED else (.12, .12, .12))
            c = _mix(b, b.m("MULTIPLY", W["fade"], b.m("ADD", .55, b.m("MULTIPLY", wide, .45))), col, pale)
            ro = b.m("ADD", rough, b.m("MULTIPLY", W["fade"], .30))
            co = b.m("MULTIPLY", coat, b.m("SUBTRACT", 1.0, W["fade"]))
        s = b.m("ADD", b.m("ADD", b.m("MULTIPLY", edge, .60), scuffed), b.m("ADD", b.m("MULTIPLY", wide, .24), b.m("MULTIPLY", fine, .30)))
        bare = b.m("MULTIPLY", past(s, b.m("SUBTRACT", 1.12, b.m("MULTIPLY", p, .70)), .05), b.m("GREATER_THAN", p, 0.0))
        c, ro = _mix(b, bare, c, BARE), _lerp(b, bare, ro, b.m("ADD", .30, b.m("MULTIPLY", fine, .20)))
        me, co = _lerp(b, bare, me, .95), b.m("MULTIPLY", co, b.m("SUBTRACT", 1.0, bare))
        run = noise(3.0, 4.0, .6, b.v("MULTIPLY", rest, (9.0, 9.0, .8)))      # … and what runs down from it
        t = b.m("ADD", b.m("ADD", b.m("MULTIPLY", edge, .22), b.m("MULTIPLY", bare, .10)), b.m("ADD", b.m("MULTIPLY", noise(5.5, 7.0, .72), .42), b.m("MULTIPLY", run, .22)))
        rust = b.m("MULTIPLY", past(t, b.m("SUBTRACT", .98, b.m("MULTIPLY", r, .58)), .16), b.m("GREATER_THAN", r, 0.0))
        if key in ("bodywear", "ironwear", "chain", "worn"):          # what slides stays bright
            rust = b.m("MULTIPLY", rust, .25)
        c = _mix(b, rust, c, _mix(b, fine, (.105, .034, .012), (.27, .10, .030)))
        ro, me, co = _lerp(b, rust, ro, .92), b.m("MULTIPLY", me, b.m("SUBTRACT", 1.0, rust)), b.m("MULTIPLY", co, b.m("SUBTRACT", 1.0, rust))
        if key in IRON:
            g = b.m("MULTIPLY", W["grease"], past(b.m("ADD", b.m("MULTIPLY", wide, .5), b.m("MULTIPLY", fine, .4)), .35, .35), clamp=True)
            g = b.m("MULTIPLY", g, .15 if key in SCUFFED and key != "castiron" else .85)
            c, ro, me = _mix(b, g, c, OIL), _lerp(b, g, ro, .24), b.m("MULTIPLY", me, b.m("SUBTRACT", 1.0, g))
    # mud from the ground up, dust on what looks up and a film of it everywhere
    low = b.m("POWER", b.m("SUBTRACT", 1.0, b.m("DIVIDE", z, 2.3), clamp=True), 1.6)
    splash = b.m("ADD", b.m("MULTIPLY", low, .80), b.m("ADD", b.m("MULTIPLY", wide, .38), b.m("MULTIPLY", fine, .22)))
    mud = b.m("MULTIPLY", past(splash, b.m("SUBTRACT", 1.42, b.m("MULTIPLY", W["dirt"], .92)), .20), b.m("MULTIPLY", b.m("GREATER_THAN", W["dirt"], 0.0), .94))
    if key in ("bodywear", "ironwear"):
        mud = b.m("MULTIPLY", mud, .55)
    film = b.m("MULTIPLY", W["dust"], b.m("ADD", b.m("MULTIPLY", up, .75), .16))
    film = b.m("MULTIPLY", film, b.m("ADD", .45, b.m("ADD", b.m("MULTIPLY", wide, .40), b.m("MULTIPLY", fine, .30))), clamp=True)
    c = _mix(b, mud, _mix(b, film, c, DUST), _mix(b, fine, MUD, b_scale(MUD, 1.6)))
    d = b.m("SUBTRACT", 1.0, b.m("MULTIPLY", b.m("SUBTRACT", 1.0, mud), b.m("SUBTRACT", 1.0, film)))
    ro, me, co = _lerp(b, d, ro, .93), b.m("MULTIPLY", me, b.m("SUBTRACT", 1.0, d)), b.m("MULTIPLY", co, b.m("SUBTRACT", 1.0, b.m("MULTIPLY", d, 1.6), clamp=True), clamp=True)
    q = b.new("ShaderNodeBsdfPrincipled")
    for k, v in (("Base Color", c), ("Roughness", ro), ("Metallic", me), ("Coat Weight", co), ("Coat Roughness", .05)):
        b.put(q.inputs[k], v)
    for k, v in (("Normal", normal), ("Coat Normal", coat_normal)):
        if v is not None:
            b.put(q.inputs[k], v)
    mx = b.new("ShaderNodeMixShader")
    b.put(mx.inputs[0], b.m("GREATER_THAN", most, 0.0))
    b.nt.links.new(clean, mx.inputs[1])
    b.nt.links.new(q.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def _lerp(b, f, x, y):
    return b.m("ADD", b.m("MULTIPLY", b.m("SUBTRACT", 1.0, f), x), b.m("MULTIPLY", f, y))


def b_scale(c, k) -> tuple:
    return tuple(q * k for q in c)
