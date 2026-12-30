"""The paint of big ships (task 0890b): plate as it is welded together, not a smooth skin. ``core/boats/looks.SHIP`` names the keys; ``boats.material`` asks here.

Everything reads ``rest`` (where a point is on its module, metres): plates of 12 x 2.6 m with their weld lines, plating that sags a few millimetres between
its frames, rust that starts at a seam and runs down, a deck where loads have stood. Sizes are real, so a longer ship has more plates, not larger ones.
"""
from __future__ import annotations

from ..core.boats import looks

UNDER_TO, BOOT_TO = .35, 1.35            # m over the water: her underwater paint ends, the boot-top ends (a big ship: she rises and sinks by metres)
RUST = ((.105, .036, .014), (.27, .115, .040))


def _seam(b, x, every, half, first=0.0):
    """1 on a line every ``every`` metres, 0 beside it."""
    d = b.m("ABSOLUTE", b.m("SUBTRACT", b.m("PINGPONG", b.m("SUBTRACT", x, first - every / 2), every / 2), every / 2))
    return b.m("SUBTRACT", 1.0, b.step(d, half * .35, half))


def _cell(b, x, y, long, wide, shift=.5):
    """A number of its own, 0 … 1, for each plate; every other row shifted."""
    row = b.m("FLOOR", b.m("DIVIDE", y, wide))
    col = b.m("FLOOR", b.m("ADD", b.m("DIVIDE", x, long), b.m("MULTIPLY", row, shift)))
    c = b.new("ShaderNodeCombineXYZ")
    b.put(c.inputs[0], col)
    b.put(c.inputs[1], row)
    w = b.new("ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    b.put(w.inputs["Vector"], c.outputs[0])
    return w.outputs["Value"]


def _butts(b, x, row_at, long, wide, half):
    """The upright welds of a wall of plates, each row shifted by half a plate."""
    row = b.m("FLOOR", b.m("DIVIDE", row_at, wide))
    return _seam(b, b.m("ADD", x, b.m("MULTIPLY", row, long / 2)), long, half)


def lit(b):
    """How brightly the rooms behind the windows shine: the ship's lamp state "window"."""
    from .lamps import _dusk
    level = b.attr("INSTANCER", "fr_lamp_window")
    return b.m("ADD", b.m("COMPARE", level, 1.0, .1), b.m("MULTIPLY", b.m("COMPARE", level, -1.0, .1), _dusk(b)))


def fill(b, key: str, out) -> None:
    """The nodes of ``key`` into the material builder ``b``, ending in the socket ``out``."""
    from .boats import WEAR, _bump, _mix, _noise, _paint, _surface
    rest = b.attr("GEOMETRY", "rest", "Vector")
    x, y, z = b.split(rest)
    link = b.nt.links.new
    if key == "cabin":                                                  # a room behind a window: dim by day, lit from dusk
        c = b.new("ShaderNodeCombineXYZ")
        for s, v, q in zip(c.inputs, (x, y, z), (2.4, 2.4, 2.9)):
            b.put(s, b.m("FLOOR", b.m("DIVIDE", v, q)))
        w = b.new("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        b.put(w.inputs["Vector"], c.outputs[0])
        r = w.outputs["Value"]
        col = _mix(b, r, (.035, .036, .036), (.16, .15, .13))
        p = b.new("ShaderNodeBsdfPrincipled")
        b.put(p.inputs["Base Color"], col)
        b.put(p.inputs["Emission Color"], _mix(b, w.outputs["Value"], (1.0, .62, .30), (1.0, .85, .66)))
        b.put(p.inputs["Emission Strength"], b.m("MULTIPLY", b.m("MULTIPLY", lit(b), b.m("GREATER_THAN", r, .42)), b.m("ADD", .35, b.m("MULTIPLY", r, 1.1))))
        link(p.outputs[0], out)
        return
    if key in looks.FLAT:
        link(_surface(b, *looks.FLAT[key]), out)
        return
    if key == "ceiling_lamp":                                           # a white cover, lit from dusk with the rooms behind the windows
        p = b.new("ShaderNodeBsdfPrincipled")
        b.put(p.inputs["Base Color"], (.80, .80, .78, 1))
        b.put(p.inputs["Emission Color"], (1.0, .86, .68, 1))
        b.put(p.inputs["Emission Strength"], b.m("ADD", .35, b.m("MULTIPLY", lit(b), 7.0)))
        link(p.outputs[0], out)
        return
    if key == "room_lamp":                                              # the lamps in a bridge one looks into by day: so bright that desks and people show behind the panes
        p = b.new("ShaderNodeBsdfPrincipled")
        b.put(p.inputs["Base Color"], (.80, .80, .78, 1))
        b.put(p.inputs["Emission Color"], (1.0, .93, .82, 1))
        b.put(p.inputs["Emission Strength"], b.m("SUBTRACT", 26.0, b.m("MULTIPLY", lit(b), 19.0)))
        link(p.outputs[0], out)
        return
    if key == "net":                                                    # wire mesh, 6 cm: the wires, and nothing between them
        wire = b.m("MAXIMUM", _seam(b, b.m("ADD", b.m("ADD", x, y), z), .085, .011), _seam(b, b.m("SUBTRACT", b.m("SUBTRACT", x, y), b.m("MULTIPLY", z, .6)), .085, .011))
        mx = b.new("ShaderNodeMixShader")
        b.put(mx.inputs[0], wire)
        link(b.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
        link(_surface(b, (.33, .34, .34), .45, .6), mx.inputs[2])
        link(mx.outputs[0], out)
        return
    if key == "tube_light":                                             # a car deck's lamps: always on, bright enough to see the deck past daylight
        p = b.new("ShaderNodeBsdfPrincipled")
        b.put(p.inputs["Base Color"], (.80, .80, .78, 1))
        b.put(p.inputs["Emission Color"], (1.0, .97, .90, 1))
        b.put(p.inputs["Emission Strength"], 26.0)
        link(p.outputs[0], out)
        return
    if key == "display":                                                # charts, radars, tables of numbers: each screen its own, always on
        side = b.m("ADD", y, b.m("MULTIPLY", x, .37))
        which = _cell(b, side, z, .62, 9.0)
        ground = _mix(b, which, (.010, .045, .085), (.012, .070, .050))
        land = b.step(_noise(b, rest, 6.5, 3.0), .54, .56)
        rows = b.m("MULTIPLY", b.m("GREATER_THAN", b.m("PINGPONG", z, .018), .010), b.m("GREATER_THAN", _noise(b, b.v("MULTIPLY", rest, (40.0, 40.0, 28.0)), 1.0, 0.0), .52))
        col = _mix(b, b.m("MULTIPLY", land, b.m("GREATER_THAN", which, .45)), ground, (.34, .27, .10))
        col = _mix(b, b.m("MULTIPLY", rows, b.m("LESS_THAN", which, .45)), col, (.30, .75, .62))
        p = b.new("ShaderNodeBsdfPrincipled")
        b.put(p.inputs["Base Color"], (.006, .008, .010, 1))
        p.inputs["Roughness"].default_value = .22
        b.put(p.inputs["Emission Color"], col)
        p.inputs["Emission Strength"].default_value = 2.6
        link(p.outputs[0], out)
        return
    if key == "winch":                                                  # grey machinery that gets grease and rust
        mid = _noise(b, rest, 2.3, 6.0, .66)
        col = _mix(b, b.step(mid, .57, .66), _mix(b, _noise(b, rest, .7, 2.0), (.20, .21, .215), (.29, .30, .30)), _mix(b, mid, *RUST))
        link(_surface(b, col, .55, normal=_bump(b, _noise(b, rest, 30.0, 3.0), .3, .002)), out)
        return
    if key == "workgear":                                               # a crane's paint, dirty from grease and sand, rust where ropes and pins rub
        mid, fine = _noise(b, rest, .8, 6.0, .66), _noise(b, rest, 7.0, 4.0, .6)
        runs = _noise(b, b.v("MULTIPLY", rest, (3.2, 3.2, .30)), 1.0, 4.0, .6)
        col = _mix(b, b.m("MULTIPLY", b.step(runs, .48, .72), .40), _paint(b, looks.SHIP[key]), (.16, .105, .050))
        rust = b.step(b.m("ADD", b.m("MULTIPLY", mid, .65), b.m("MULTIPLY", fine, .35)), .575, .635)
        col = _mix(b, b.m("MULTIPLY", rust, .80), col, _mix(b, fine, *RUST))
        link(_surface(b, col, b.m("ADD", .42, b.m("MULTIPLY", rust, .35)), normal=_bump(b, fine, .15, .002)), out)
        return
    if key == "workpipe":                                               # black paint that sand and ground took off: bare steel on what sticks out, rust round it
        mid, fine = _noise(b, rest, 1.1, 6.0, .66), _noise(b, rest, 9.0, 4.0, .6)
        drag = _noise(b, b.v("MULTIPLY", rest, (.35, 5.0, 5.0)), 1.0, 5.0, .62)
        col = _mix(b, _noise(b, rest, .35, 3.0), (.030, .030, .031), (.070, .062, .056))
        rust = b.step(b.m("ADD", b.m("MULTIPLY", mid, .7), b.m("MULTIPLY", fine, .3)), .49, .60)
        col = _mix(b, b.m("MULTIPLY", rust, .85), col, _mix(b, fine, (.085, .034, .016), (.21, .095, .040)))
        bare = b.step(b.m("ADD", b.m("MULTIPLY", drag, .75), b.m("MULTIPLY", fine, .25)), .57, .63)
        col = _mix(b, b.m("MULTIPLY", bare, .55), col, (.23, .215, .20))
        link(_surface(b, col, b.m("SUBTRACT", .72, b.m("MULTIPLY", bare, .28)), normal=_bump(b, fine, .3, .004)), out)
        return
    if key == "sand":                                                   # wet sand, darker where the water stands in it, small runs on its slopes
        big, fine = _noise(b, rest, .22, 5.0, .6), _noise(b, rest, 18.0, 5.0, .7)
        runs = _noise(b, rest, 1.5, 6.0, .68)
        col = _mix(b, b.step(big, .34, .68), (.165, .112, .066), (.33, .245, .155))
        col = _mix(b, b.m("MULTIPLY", b.step(runs, .50, .66), .45), col, (.125, .085, .052))
        col = _mix(b, b.m("MULTIPLY", fine, .35), col, (.40, .31, .21))
        wet = b.step(big, .60, .36)
        h = b.m("ADD", b.m("MULTIPLY", runs, .050), b.m("MULTIPLY", fine, .010))
        link(_surface(b, col, b.m("SUBTRACT", .92, b.m("MULTIPLY", wet, .42)), normal=_bump(b, h, 1.0, 1.0)), out)
        return
    if key == "muddy":                                                  # water full of sand
        wave = b.m("ADD", b.m("MULTIPLY", _noise(b, rest, .9, 3.0), .06), b.m("MULTIPLY", _noise(b, rest, 5.0, 3.0), .010))
        foam = b.step(b.m("ADD", b.m("MULTIPLY", _noise(b, rest, .5, 4.0, .6), .6), b.m("MULTIPLY", _noise(b, rest, 7.0, 5.0, .7), .4)), .575, .63)
        col = _mix(b, _noise(b, rest, .16, 4.0, .6), (.105, .070, .040), (.21, .150, .092))
        col = _mix(b, b.m("MULTIPLY", foam, .5), col, (.42, .36, .28))
        link(_surface(b, col, b.m("ADD", .08, b.m("MULTIPLY", foam, .5)), normal=_bump(b, wave, 1.0, 1.0)), out)
        return
    if key in ("timber", "rusty"):
        if key == "timber":
            grain = _noise(b, b.v("MULTIPLY", rest, (9.0, 1.2, 14.0)), 1.0, 5.0, .65)
            each = _cell(b, x, y, 2.4, .31)
            col = _mix(b, grain, _mix(b, each, (.20, .125, .070), (.33, .23, .135)), (.115, .075, .045))
            link(_surface(b, col, .85, normal=_bump(b, grain, .5, .006)), out)
        else:
            mid = _noise(b, rest, 1.9, 6.0, .68)
            col = _mix(b, b.step(mid, .40, .66), (.050, .040, .036), b.v("SCALE", _mix(b, _noise(b, rest, 14.0, 4.0), *RUST), scale=.62))
            link(_surface(b, col, .8, normal=_bump(b, _noise(b, rest, 40.0, 4.0), .4, .003)), out)
        return
    wear = b.attr("INSTANCER", WEAR)
    col = _paint(b, looks.SHIP[key])
    big, mid, fine = _noise(b, rest, .085, 4.0, .6), _noise(b, rest, .9, 5.0, .62), _noise(b, rest, 7.0, 4.0, .65)
    if key == "laydeck":
        link(_deck(b, rest, x, y, col, wear, big, mid, fine), out)
        return
    used, key = key in ("leg", "leg_wet", "deckbox"), {"leg": "brow", "leg_wet": "belly", "deckbox": "topside"}.get(key, key)      # (task 0890c: a platform's own sides: never in a dock for years)
    belly, waterline, key = key == "belly", key == "shell", "shell" if key in ("belly", "topside") else key                  # (the same plates, in the paint for under water: the shape says where it ends)
    hull = key in ("shell", "brow")
    key = "upper" if key == "brow" else key                             # (the white plates of the bow: laid like the side, worn like the house)
    along = b.m("SUBTRACT", x, b.m("ABSOLUTE", y))                                              # (round the bow and round a corner the way goes on across)
    long, wide = (12.0, 2.3) if hull else (9.0, 2.9) if key == "upper" else (6.0, 2.4)
    level = b.m("ADD", z, 200 * wide)
    rib, row = (2.4, 2.3) if hull else (.80, .86)                              # plates of a side sag between its deep frames, thin walls between every stiffener
    sag = b.m("MULTIPLY", b.m("ABSOLUTE", b.m("SINE", b.m("MULTIPLY", along, 3.14159 / rib))), b.m("ABSOLUTE", b.m("SINE", b.m("MULTIPLY", z, 3.14159 / row))))
    deep = b.m("MULTIPLY", b.step(_noise(b, rest, .30, 2.0), .28, .78), {"shell": .026, "casing": .013}.get(key, .0085))
    butts = _butts(b, along, level, long, wide, .045)
    if hull:                                                            # none right at the stem, where the way round turns back on itself
        t = b.new("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
        b.put(t.inputs[0], b.new("ShaderNodeNewGeometry").outputs["True Normal"])
        butts = b.m("MULTIPLY", butts, b.m("SUBTRACT", 1.0, b.step(b.split(t.outputs[0])[0], .50, .58)))
    seams = b.m("MAXIMUM", _seam(b, level, wide, .055), butts)
    each = _cell(b, along, level, long, wide)
    h = b.m("ADD", b.m("MULTIPLY", b.m("MULTIPLY", sag, deep), -1.0), b.m("ADD", b.m("MULTIPLY", seams, .007), b.m("MULTIPLY", _noise(b, rest, .42, 2.0), .040)))
    normal = _bump(b, h, 1.0, 1.0)
    rough = {"shell": .52, "casing": .50}.get(key, .40)
    col = _mix(b, .5, col, b.v("SCALE", col, scale=b.m("ADD", .90, b.m("MULTIPLY", each, .20)) if hull and not waterline else b.m("ADD", .80, b.m("MULTIPLY", each, .40))))                      # no two plates dried alike
    streak = _noise(b, b.v("MULTIPLY", rest, (1.9, 1.9, .085)), 1.0, 5.0, .66)
    if key == "shell":
        edge = b.m("ADD", z, b.m("MULTIPLY", b.m("SUBTRACT", fine, .5), .02))
        under, boot = b.m("LESS_THAN", edge, UNDER_TO), b.m("LESS_THAN", edge, BOOT_TO)
        dark = lambda c: b.v("SCALE", c, scale=b.m("ADD", .84, b.m("MULTIPLY", each, .30)))                          # noqa: E731
        if belly:
            col = dark(_paint(b, "under"))
        elif waterline:
            col = _mix(b, boot, col, dark(_paint(b, "boot")))
            col = _mix(b, under, col, dark(_paint(b, "under")))
        rub = b.m("MULTIPLY", b.step(b.m("ADD", _noise(b, b.v("MULTIPLY", rest, (.10, .10, 2.6)), 1.0, 6.0, .7), b.m("MULTIPLY", fine, .08)), .62, .73), wear)     # where tugs and quays rub
        col = _mix(b, b.m("MULTIPLY", rub, .45), col, _mix(b, b.step(fine, .45, .6), b.v("ADD", b.v("SCALE", col, scale=.55), (.05, .05, .05)), RUST[0]))
        slime = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.step(b.m("SUBTRACT", z, b.m("MULTIPLY", streak, 1.3)), -.70, .25)), wear)
        col = _mix(b, b.m("MULTIPLY", slime, .55), col, (.052, .060, .034))
        salt = b.m("MULTIPLY", b.m("MULTIPLY", b.step(streak, .46, .74), b.m("SUBTRACT", 1.0, b.step(z, .4, 9.0))), wear)
        col = _mix(b, b.m("MULTIPLY", salt, .28), col, (.30, .305, .29))
        rough = b.m("ADD", .50, b.m("ADD", b.m("MULTIPLY", under, .18), b.m("MULTIPLY", rub, .20)))
    else:
        run = b.m("MULTIPLY", b.step(streak, .45, .74), wear)
        col = _mix(b, b.m("MULTIPLY", run, .60 if key == "upper" else .45), col, b.v("ADD", b.v("SCALE", col, scale=.60), (.028, .024, .016)))
        soot = b.m("MULTIPLY", b.step(big, .50, .72), wear)
        col = _mix(b, b.m("MULTIPLY", soot, .35), col, b.v("SCALE", col, scale=.70))
    from_seam = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", streak, .72), b.m("MULTIPLY", mid, .30)), .600, .700), wear)       # rust that runs
    spots = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", fine, .5), b.m("ADD", b.m("MULTIPLY", mid, .5), b.m("MULTIPLY", seams, .06))), .625, .660), b.m("MULTIPLY", wear, 1.4, clamp=True))
    rust = b.m("MAXIMUM", b.m("MULTIPLY", from_seam, .62), spots)
    col = _mix(b, b.m("MULTIPLY", rust, .85), col, _mix(b, fine, *RUST))
    col = _mix(b, b.m("MULTIPLY", seams, .26 if hull and not waterline else .50), col, b.v("SCALE", col, scale=.45))
    if used:
        col, rust = _years(b, rest, along, z, level, col, rust, wear, big, mid, fine, seams, streak)
        if belly:                                                       # what grew on her at work and dried when she rose: a pale crust, thickest low down, scraped off in stripes
            crust = b.step(b.m("ADD", b.m("MULTIPLY", big, .50), b.m("ADD", b.m("MULTIPLY", mid, .30), b.m("MULTIPLY", streak, .26))), .47, .62)
            pale = _mix(b, fine, (.115, .085, .055), (.33, .275, .20))
            col = _mix(b, b.m("MULTIPLY", crust, b.m("MULTIPLY", wear, 2.6, clamp=True)), col, _mix(b, .30, pale, col))
            t = b.new("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
            b.put(t.inputs[0], b.new("ShaderNodeNewGeometry").outputs["True Normal"])
            mud = b.m("MULTIPLY", b.step(b.split(t.outputs[0])[2], .55, .90), b.m("MULTIPLY", wear, 6.0, clamp=True))          # on what lies flat under water it stays: weed and mud, dark and wet; none on a new one
            col = _mix(b, mud, col, _mix(b, mid, (.030, .034, .020), (.105, .092, .058)))
            rough = b.m("ADD", rough, .15)
    link(_surface(b, col, b.m("ADD", rough, b.m("MULTIPLY", rust, .35)), 0.0, .10 if key == "shell" else .22, normal), out)


def _years(b, rest, along, z, level, col, rust, wear, big, mid, fine, seams, streak):
    """A platform's side after years at sea: plates painted over in another tone, broad brown runs that start at seams and fade downwards, dirty water, bare places."""
    from .boats import _mix, _noise
    patch = _cell(b, b.m("ADD", along, b.m("MULTIPLY", b.m("SUBTRACT", mid, .5), .25)), level, 4.1, 1.7, .31)       # painted over with a roller, by hand
    fresh = b.m("MULTIPLY", b.m("GREATER_THAN", patch, .93), b.m("MULTIPLY", wear, 1.8, clamp=True))
    col = _mix(b, b.m("MULTIPLY", fresh, .75), col, b.v("ADD", b.v("SCALE", col, scale=.80), (.035, .036, .038)))
    dirt = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", big, .55), b.m("MULTIPLY", streak, .45)), .42, .62), b.m("MULTIPLY", wear, 1.8, clamp=True))
    col = _mix(b, b.m("MULTIPLY", dirt, .60), col, b.v("ADD", b.v("SCALE", col, scale=.48), (.030, .024, .014)))
    long = _noise(b, b.v("MULTIPLY", rest, (1.15, 1.15, .035)), 1.0, 5.0, .62)                                     # runs of ten metres and more, narrow
    where = b.step(_noise(b, b.v("ADD", rest, (13.0, 5.0, 40.0)), .075, 3.0), .40, .56)
    run = b.m("MULTIPLY", b.m("MULTIPLY", b.step(b.m("ADD", long, b.m("MULTIPLY", b.m("SUBTRACT", fine, .5), .10)), .47, .60), where), b.m("MULTIPLY", wear, 2.6, clamp=True))
    col = _mix(b, b.m("MULTIPLY", run, .80), col, _mix(b, mid, (.095, .034, .013), (.23, .095, .032)))
    bare = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", mid, .55), b.m("ADD", b.m("MULTIPLY", fine, .35), b.m("MULTIPLY", big, .20))), .635, .665), b.m("MULTIPLY", wear, 1.5, clamp=True))
    col = _mix(b, bare, col, _mix(b, fine, *RUST))
    at_seam = b.m("MULTIPLY", b.m("MULTIPLY", seams, b.step(mid, .46, .60)), wear)
    col = _mix(b, b.m("MULTIPLY", at_seam, .7), col, RUST[1])
    return col, b.m("MAXIMUM", rust, b.m("MAXIMUM", bare, b.m("MULTIPLY", run, .7)))


def _deck(b, rest, x, y, col, wear, big, mid, fine):
    """A deck that is loaded, welded on, ground off and loaded again."""
    from .boats import _bump, _mix, _noise, _surface
    seams = b.m("MAXIMUM", _seam(b, y, 3.0, .040, 1.5), _butts(b, x, b.m("ADD", y, 301.5), 12.0, 3.0, .040))
    each = _cell(b, x, b.m("ADD", y, 301.5), 12.0, 3.0)
    paint = _mix(b, .6, col, b.v("SCALE", col, scale=b.m("ADD", .90, b.m("MULTIPLY", each, .20))))
    bent = b.v("ADD", rest, b.v("SCALE", b.v("SUBTRACT", _noise_colour(b, rest, .8), (.5, .5, .5)), scale=.22))
    bx, by, _z = b.split(bent)
    lay = _cell(b, bx, by, 13.0, 6.5, .37)                              # squares where cribbing stood and heat went through the paint
    lay2 = _cell(b, by, bx, 8.7, 3.4, .41)
    much = b.step(_noise(b, b.v("ADD", rest, (31.0, 7.0, 0.0)), .021, 2.0), .40, .62)          # one end of the deck has been worked on more than the other
    old = b.m("MULTIPLY", b.m("MAXIMUM", b.m("GREATER_THAN", b.m("ADD", lay, b.m("MULTIPLY", much, .20)), .93), b.m("GREATER_THAN", b.m("ADD", lay2, b.m("MULTIPLY", much, .10)), .95)), b.step(b.m("ADD", b.m("MULTIPLY", mid, .7), b.m("MULTIPLY", fine, .4)), .36, .46))
    worn = b.step(b.m("ADD", b.m("MULTIPLY", big, .66), b.m("ADD", b.m("MULTIPLY", mid, .24), b.m("MULTIPLY", fine, .14))), .575, .612)
    rust = b.m("MULTIPLY", b.m("MAXIMUM", old, worn), b.m("MULTIPLY", wear, 2.2, clamp=True))
    speck = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", fine, .6), b.m("MULTIPLY", mid, .4)), .575, .64), b.m("MULTIPLY", wear, 1.4, clamp=True))
    brown = _mix(b, b.step(b.m("ADD", b.m("MULTIPLY", fine, .4), b.m("ADD", b.m("MULTIPLY", mid, .5), b.m("MULTIPLY", each, .10))), .36, .66), (.115, .052, .026), (.30, .165, .085))
    c = _mix(b, b.m("MULTIPLY", b.step(mid, .42, .68), b.m("MULTIPLY", wear, 1.1, clamp=True)), paint, b.v("ADD", b.v("SCALE", paint, scale=.62), (.055, .050, .042)))
    c = _mix(b, b.m("MAXIMUM", b.m("MULTIPLY", rust, .88), b.m("MULTIPLY", speck, .7)), c, brown)
    for turn, at in (((.10, 3.4, 1.0), .69), ((3.0, .16, 1.0), .705)):  # what was dragged over it
        cut = b.step(_noise(b, b.v("MULTIPLY", rest, turn), 1.0, 6.0, .64), at, at + .015)
        c = _mix(b, b.m("MULTIPLY", cut, .55), c, (.27, .26, .24))
    wet = b.m("MULTIPLY", b.step(_noise(b, rest, .16, 3.0, .55), .60, .66), .6)
    c = _mix(b, wet, c, b.v("SCALE", c, scale=.55))
    c = _mix(b, b.m("MULTIPLY", seams, .50), c, b.v("SCALE", c, scale=.38))
    rough = b.m("SUBTRACT", .84, b.m("MULTIPLY", wet, .58))
    h = b.m("ADD", b.m("MULTIPLY", seams, .006), b.m("ADD", b.m("MULTIPLY", _noise(b, rest, .35, 2.0), .02), b.m("MULTIPLY", _noise(b, rest, 45.0, 3.0), b.m("SUBTRACT", .003, b.m("MULTIPLY", wet, .0035)))))
    return _surface(b, c, rough, normal=_bump(b, h, 1.0, 1.0))


def _noise_colour(b, vec, scale):
    nd = b.new("ShaderNodeTexNoise")
    b.put(nd.inputs["Vector"], vec)
    nd.inputs["Scale"].default_value = scale
    return nd.outputs[1]
