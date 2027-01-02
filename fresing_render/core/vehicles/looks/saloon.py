"""What the inside of a metro and a tram is made of (task 0905h), for the level "Full": seen from half a metre. Colour, roughness, metal, coat, dirt as in every
file of this folder – what the picture on the page and the far shapes use –; the surface itself (weave, flecks, scratches, wear) is worked out by the shader
``blender/vehicle_room.py``, which goes by ``ROOM``: look -> (kind of surface, further colours)."""

LOOKS = {
    "room_wall": ((.700, .698, .688), .34, 0, .15, .3), "room_panel": ((.740, .738, .730), .38, 0, .10, .2), "room_dark": ((.040, .042, .046), .52, 0, 0, .4),
    "room_floor": ((.115, .120, .128), .46, 0, .05, 1.0), "room_lino": ((.180, .132, .093), .48, 0, .05, 1.0), "room_grit": ((.640, .430, .020), .78, 0, 0, 1.0),
    "room_cloth": ((.020, .050, .165), .92, 0, 0, .5), "room_cloth_b": ((.165, .036, .026), .92, 0, 0, .5), "room_shell": ((.150, .156, .164), .44, 0, 0, .3),
    "room_steel": ((.580, .570, .550), .27, 1, 0, .2), "room_yellow": ((.780, .480, .012), .32, 0, .35, .2), "room_red": ((.540, .022, .016), .32, 0, .35, .2),
    "room_blue": ((.018, .085, .330), .32, 0, .35, .2), "room_rubber": ((.020, .020, .021), .66, 0, 0, .5), "room_alu": ((.480, .485, .490), .36, 1, 0, .3),
    "room_paper": ((.720, .715, .690), .30, 0, .10, .1), "room_ink": ((.016, .017, .020), .36, 0, 0, .1), "room_wood": ((.400, .190, .075), .36, 0, .20, .3),
    "room_screen": ((.006, .006, .007), .07, 0, 0, .1), "room_cap": ((.030, .400, .110), .30, 0, .2, .1), "room_dirt": ((.030, .027, .023), .90, 0, 0, 0),
    "room_lit_white": ((.86, .90, .95), .4, 0, 0, 0), "room_lit_amber": ((1.0, .42, .03), .4, 0, 0, 0), "room_lit_green": ((.05, .85, .18), .4, 0, 0, 0),
    "room_lit_blue": ((.03, .13, .62), .4, 0, 0, 0), "room_lit_red": ((.95, .03, .02), .4, 0, 0, 0),
    # the passage's folds, seen from inside
    "room_fold": ((.100, .104, .110), .62, 0, 0, .7),
    # people
    "room_skin_a": ((.560, .300, .205), .46, 0, 0, 0), "room_skin_b": ((.300, .145, .085), .44, 0, 0, 0), "room_skin_c": ((.105, .050, .030), .42, 0, 0, 0),
    "room_lip": ((.420, .165, .125), .40, 0, 0, 0), "room_lip_dark": ((.150, .058, .046), .38, 0, 0, 0), "room_eye": ((.40, .38, .355), .16, 0, 0, 0), "room_iris": ((.075, .040, .022), .10, 0, 0, 0),
    "room_hair_dark": ((.009, .007, .006), .50, 0, 0, 0), "room_hair_brown": ((.048, .024, .011), .50, 0, 0, 0), "room_hair_fair": ((.270, .155, .060), .50, 0, 0, 0), "room_hair_grey": ((.260, .255, .250), .48, 0, 0, 0),
    "room_denim": ((.030, .055, .115), .88, 0, 0, 0), "room_denim_dark": ((.012, .015, .026), .88, 0, 0, 0), "room_twill": ((.225, .175, .110), .88, 0, 0, 0), "room_black": ((.013, .013, .015), .86, 0, 0, 0),
    "room_wool_grey": ((.120, .122, .128), .95, 0, 0, 0), "room_wool_camel": ((.330, .200, .095), .95, 0, 0, 0), "room_wool_navy": ((.013, .021, .050), .95, 0, 0, 0), "room_wool_green": ((.040, .070, .045), .95, 0, 0, 0),
    "room_knit_red": ((.270, .024, .028), .95, 0, 0, 0), "room_knit_cream": ((.560, .500, .390), .95, 0, 0, 0), "room_shell_rust": ((.360, .095, .022), .58, 0, 0, 0), "room_shell_teal": ((.016, .120, .135), .58, 0, 0, 0),
    "room_leather": ((.060, .028, .014), .40, 0, .15, 0), "room_sole": ((.600, .595, .570), .55, 0, 0, 0),
}
GLASS = {"room_pane": (.90, .935, .925)}

# look -> the kind of surface and what else it needs
ROOM = {
    "room_wall": ("laminate",), "room_panel": ("panel",), "room_dark": ("plastic",), "room_shell": ("plastic",), "room_floor": ("floor", (.34, .35, .36), (.022, .023, .026), (.10, .17, .30)),
    "room_lino": ("lino", (.300, .222, .150), (.078, .056, .040)), "room_grit": ("grit",), "room_cloth": ("cloth", (.055, .145, .420), (.300, .360, .440), (.480, .260, .040)),
    "room_cloth_b": ("cloth", (.330, .085, .050), (.440, .300, .190), (.070, .090, .150)), "room_steel": ("steel",), "room_alu": ("steel",), "room_yellow": ("powder",), "room_red": ("powder",),
    "room_blue": ("powder",), "room_rubber": ("rubber",), "room_fold": ("rubber",), "room_pane": ("pane",), "room_paper": ("paper",), "room_ink": ("paper",), "room_wood": ("wood", (.195, .083, .030)),
    "room_screen": ("screen",), "room_cap": ("paper",), "room_dirt": ("rubber",),
    "room_lit_white": ("lit", 1.1), "room_lit_amber": ("lit", 1.3), "room_lit_green": ("lit", 1.0), "room_lit_blue": ("lit", 1.0), "room_lit_red": ("lit", 1.3),
    "room_skin_a": ("skin",), "room_skin_b": ("skin",), "room_skin_c": ("skin",), "room_lip": ("skin",), "room_lip_dark": ("skin",), "room_eye": ("screen",), "room_iris": ("screen",),
    **{"room_hair_" + k: ("hair",) for k in ("dark", "brown", "fair", "grey")},
    "room_denim": ("denim",), "room_denim_dark": ("denim",), "room_twill": ("twill",), "room_black": ("twill",),
    "room_wool_grey": ("wool",), "room_wool_camel": ("wool",), "room_wool_navy": ("wool",), "room_wool_green": ("wool",), "room_knit_red": ("knit",), "room_knit_cream": ("knit",),
    "room_shell_rust": ("nylon",), "room_shell_teal": ("nylon",), "room_leather": ("leather",), "room_sole": ("rubber",),
}

# Invented sets, linear RGB. Cloth, grab poles, flooring, wall laminate, lamp light.
TRIMS = {
    "walnut": ("Walnut and garnet", (.23, .019, .042), (.56, .28, .045), (.19, .092, .042), (.64, .45, .26), (1., .73, .42)),
    "fern": ("Fern and cream", (.018, .148, .090), (.81, .49, .11), (.10, .118, .072), (.79, .71, .51), (1., .82, .58)),
    "indigo": ("Indigo and coral", (.042, .036, .255), (.76, .079, .032), (.075, .087, .13), (.61, .65, .76), (.90, .95, 1.)),
    "lagoon": ("Lagoon and lemon", (.008, .182, .23), (.87, .65, .008), (.072, .133, .143), (.62, .77, .77), (.80, .96, 1.)),
    "plum": ("Plum and silver", (.194, .023, .16), (.48, .53, .59), (.132, .090, .13), (.79, .68, .69), (1., .90, .80)),
    "ember": ("Ember and graphite", (.39, .061, .016), (.043, .065, .072), (.065, .072, .075), (.64, .64, .60), (1., .96, .88)),
}


def _register_trim(key, cloth, post, floor, wall):
    old = key in ("walnut", "fern")
    for role, base, colour in (("cloth", "room_cloth", cloth), ("post", "room_steel" if key == "plum" else "room_yellow", post),
                               ("floor", "room_lino" if old else "room_floor", floor), ("wall", "room_wall", wall)):
        name = f"room_{role}_{key}"
        LOOKS[name] = (colour, *LOOKS[base][1:])
        ROOM[name] = ROOM[base]
        if role == "cloth":
            ROOM[name] = ("cloth", tuple(min(.95, c * 1.8 + .03) for c in cloth), wall, post)
        elif base == "room_lino":
            ROOM[name] = ("lino", tuple(c * 1.5 for c in floor), tuple(c * .56 for c in floor))


for _key, (_label, *_colours, _lamp) in TRIMS.items():
    _register_trim(_key, *_colours)
