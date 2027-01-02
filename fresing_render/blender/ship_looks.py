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


def sea_wet(b, col, rough, arrived=None):
    """(colour, roughness) of steel the sea has been over (task 0890f): dark and shining up to where the water stood, running dry in patches from above, a
    white line where it stands now. The numbers a picture come from ``ship_water.keys``; a ship that never went under has none of them and looks as before."""
    from .boats import _mix, _noise
    to, much, sea = (b.attr("INSTANCER", "fr_ship_" + n) for n in ("wet", "shine", "sea"))
    g = b.new("ShaderNodeNewGeometry")
    x, y, z = b.split(g.outputs["Position"])
    p = b.new("ShaderNodeCombineXYZ")
    for s, v, q in zip(p.inputs, (x, y, z), (1.0, 1.0, .12)):
        b.put(s, b.m("MULTIPLY", v, q))
    runs = _noise(b, p.outputs[0], 1.3, 4.0, .62)
    rest = b.attr("GEOMETRY", "rest", "Vector")
    high = b.split(rest)[2]                                             # over her own water line, so it turns with her
    on = b.m("GREATER_THAN", to, .01)
    below = b.m("SUBTRACT", 1.0, b.step(b.m("SUBTRACT", high, b.m("ADD", to, b.m("MULTIPLY", runs, .25))), -.06, .06))
    left = b.step(b.m("SUBTRACT", much, b.m("MULTIPLY", b.m("SUBTRACT", runs, .30), 1.1)), .25, .55)
    upright = b.m("SUBTRACT", 1.0, b.step(b.m("ABSOLUTE", b.split(g.outputs["True Normal"])[2]), .35, .75))      # (a flat deck lies near the water all over at once)
    flat = b.attr("INSTANCER", "fr_ship_flat")
    if arrived is not None:
        flat = b.m("MAXIMUM", flat, arrived)
    deck = b.m("MAXIMUM", upright, flat)
    share = b.m("MULTIPLY", b.m("MULTIPLY", on, deck), b.m("MULTIPLY", below, left))
    foam = b.m("MULTIPLY", on, b.m("SUBTRACT", 1.0, b.step(b.m("ABSOLUTE", b.m("SUBTRACT", b.m("SUBTRACT", z, sea), b.m("MULTIPLY", b.m("SUBTRACT", runs, .4), .5))), .03, .16)))
    foam = b.m("MULTIPLY", foam, upright)
    col = _mix(b, b.m("MULTIPLY", share, .62), col, b.v("SCALE", col, scale=.42))
    col = _mix(b, b.m("MULTIPLY", foam, .55), col, (.72, .77, .77))
    return col, b.m("ADD", b.m("MULTIPLY", rough, b.m("SUBTRACT", 1.0, share)), b.m("MULTIPLY", share, .13))


def fill(b, key: str, out, arrivals=None) -> None:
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
    if key in ("lamp_warm", "screen_blue", "screen_green"):     # (task 0890e1: what one sees through a bridge's panes)
        p = b.new("ShaderNodeBsdfPrincipled")
        p.inputs["Roughness"].default_value = .3
        if key == "lamp_warm":
            b.put(p.inputs["Base Color"], (.7, .7, .66))
            b.put(p.inputs["Emission Color"], (1.0, .78, .52))
            b.put(p.inputs["Emission Strength"], b.m("MULTIPLY", lit(b), 14.0))
        else:                                                           # rings of a radar, lines of a chart
            u, v = b.m("ADD", y, 40.0), b.m("ADD", b.m("ADD", z, x), 40.0)
            grid = b.m("MAXIMUM", _seam(b, u, .072, .006), _seam(b, v, .055, .006))
            w = b.new("ShaderNodeTexNoise")
            b.put(w.inputs["Vector"], rest)
            w.inputs["Scale"].default_value = 9.0
            tone = ((.01, .05, .10), (.10, .42, .75)) if key == "screen_blue" else ((.01, .06, .035), (.12, .60, .26))
            col = _mix(b, b.m("MAXIMUM", b.m("MULTIPLY", grid, .5), b.step(w.outputs[0], .52, .60)), *tone)
            b.put(p.inputs["Base Color"], (.01, .012, .014))
            b.put(p.inputs["Emission Color"], col)
            p.inputs["Emission Strength"].default_value = 1.6
        link(p.outputs[0], out)
        return
    if key == "leg":                                                    # tar-black steel, grey where it slid through its guides, brown and pale where the sea stood
        mid, long = _noise(b, rest, 1.3, 6.0, .66), _noise(b, b.v("MULTIPLY", rest, (2.4, 2.4, .05)), 1.0, 5.0, .62)
        wear = b.attr("INSTANCER", WEAR)
        ring = _seam(b, b.m("ADD", z, 400.0), 3.0, .035)
        col = _mix(b, _cell(b, b.m("ADD", x, y), b.m("ADD", z, 400.0), 9.0, 3.0), (.020, .021, .024), (.033, .034, .037))
        col = _mix(b, b.m("MULTIPLY", b.step(long, .50, .72), b.m("ADD", .25, wear)), col, (.085, .083, .080))
        col = _mix(b, b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", mid, .7), b.m("MULTIPLY", long, .3)), .58, .68), b.m("MULTIPLY", wear, 1.2, clamp=True)), col, _mix(b, mid, *RUST))
        col = _mix(b, b.m("MULTIPLY", ring, .6), col, (.010, .010, .011))
        link(_surface(b, col, .56, normal=_bump(b, b.m("ADD", b.m("MULTIPLY", ring, .006), b.m("MULTIPLY", _noise(b, rest, 22.0, 3.0), .0015)), 1.0, 1.0)), out)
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
        arrived = None
        if arrivals is not None:
            image, grid = arrivals
            # Pixel centres coincide with the deck grid. Sample only the nearest plate so
            # an unreachable neighbour never supplies an arrival time.
            tex = b.new("ShaderNodeTexImage", image=image, interpolation="Closest", extension="EXTEND")
            uv = b.v("SUBTRACT", rest, (grid.x0 - .5 * grid.dx, grid.y0 - .5 * grid.dx, 0.))
            b.put(tex.inputs["Vector"], b.v("DIVIDE", uv, ((grid.nx + 1) * grid.dx, (grid.ny + 1) * grid.dx, 1.)))
            when = b.split(tex.outputs["Color"])[0]
            arrived = b.m("GREATER_THAN", b.attr("VIEW_LAYER", "frame_current"), when)
        link(_deck(b, rest, x, y, col, wear, big, mid, fine, arrived), out)
        return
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
    col, rough = sea_wet(b, col, b.m("ADD", rough, b.m("MULTIPLY", rust, .35)))
    link(_surface(b, col, rough, 0.0, .10 if key == "shell" else .22, normal), out)


def _deck(b, rest, x, y, col, wear, big, mid, fine, arrived):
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
    c, rough = sea_wet(b, c, rough, arrived)
    return _surface(b, c, rough, normal=_bump(b, h, 1.0, 1.0))


def _noise_colour(b, vec, scale):
    nd = b.new("ShaderNodeTexNoise")
    b.put(nd.inputs["Vector"], vec)
    nd.inputs["Scale"].default_value = scale
    return nd.outputs[1]
