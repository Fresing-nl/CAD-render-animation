"""What the yard's things are made of, by word (task 1015d): (family, colour "" = the thing's own, roughness, a number the family reads).

A new look is one line here; ``blender/yard_looks.py`` makes the material of its family. Wear is no look: the materials read it from the
thing they stand on, and at wear 0 every one of them is clean."""

LOOKS = {
    # painted steel: chips at the edges, rust that runs, a faded skin
    "paint": ("paint", "", .38, 1.0), "paint2": ("paint", "#4a4f54", .42, 1.0), "paint_red": ("paint", "#a3251f", .38, 1.0), "paint_yellow": ("paint", "#e0a512", .4, 1.0),
    "paint_blue": ("paint", "#1f4e8c", .38, 1.0), "lens_own": ("paint", "", .12, 0.0), "primer": ("paint", "#7c3b2c", .6, .6), "dark_steel": ("paint", "#26292c", .5, .8), "coated": ("paint", "#1c1d1f", .45, .3),
    "render": ("concrete", "#c9c4b6", .9, .3), "brick": ("concrete", "#8c4a35", .9, .5),
    "tank": ("paint", "#dcdcd6", .35, .7), "bottle": ("paint", "#5c6268", .4, .8), "shoulder_white": ("paint", "#e4e4df", .4, .8), "shoulder_black": ("paint", "#1b1c1e", .4, .8),
    "shoulder_green": ("paint", "#2f6a3f", .4, .8), "shoulder_maroon": ("paint", "#6b2420", .4, .8), "hazard": ("stripes", "#e8b010", .45, .2), "hazard_red": ("stripes", "#e6e4df", .45, .2),
    # bare metal
    "zinc": ("metal", "#9ea3a6", .45, .35), "zinc_sheet": ("metal", "#a9adaf", .38, .35), "steel": ("metal", "#77797b", .42, 1.0), "mill": ("metal", "#4b4e52", .5, 1.6),
    "chrome": ("metal", "#c9ccce", .08, .1), "alu": ("metal", "#b4b7b9", .38, .1), "stainless": ("metal", "#b3b4b2", .26, .05), "brass": ("metal", "#b08a3c", .32, .1),
    "wire_rope": ("wire", "#6d6f70", .45, 1.0), "tread": ("tread", "#85888a", .42, .6), "rusty": ("rust", "#5a3a29", .88, 1.0),
    # wood
    "wood": ("wood", "#b48a58", .75, 1.0), "wood_dark": ("wood", "#6d5338", .85, 1.0), "ply": ("wood", "#9a7650", .6, .5), "ply_grey": ("wood", "#8d8a83", .8, .4),
    # concrete, sand and what lies in heaps
    "concrete": ("concrete", "#a29f97", .92, 1.0), "concrete_wet": ("concrete", "#6b6a65", .55, 1.0),
    "heap_sand": ("heap", "#b89a68", .95, .0025), "heap_gravel": ("heap", "#8d8880", .9, .022), "heap_coal": ("heap", "#17181a", .55, .035), "heap_ore": ("heap", "#6b3524", .9, .03),
    "heap_salt": ("heap", "#dcdad4", .7, .005), "heap_chips": ("heap", "#a5824f", .9, .02), "heap_soil": ("heap", "#4a3726", .97, .014),
    # rubber, plastic, cloth
    "rubber": ("rubber", "#1a1a1b", .7, 1.0), "tyre": ("rubber", "#1d1d1e", .82, 1.2), "belt": ("rubber", "#202021", .75, 1.0), "hose": ("rubber", "#1b1c1d", .55, .8), "cable": ("rubber", "#151617", .5, .6),
    "wrapped": ("rubber", "#1f2220", .8, .5),
    "plastic": ("plastic", "", .4, 1.0), "plastic_black": ("plastic", "#1a1b1d", .5, 1.0), "plastic_blue": ("plastic", "#1c5fa8", .38, 1.0), "plastic_red": ("plastic", "#b3241d", .38, 1.0),
    "plastic_green": ("plastic", "#2b7a43", .4, 1.0), "plastic_orange": ("plastic", "#e0561a", .42, 1.0), "plastic_white": ("plastic", "#deded9", .4, 1.0), "tank_white": ("plastic", "#d9dcd8", .35, 1.0),
    "cardboard": ("plastic", "#a5804f", .92, .6), "insulation": ("cloth", "#b7a873", .95, .5), "wrap": ("plastic", "#c9cfd2", .2, .5), "tarp": ("cloth", "", .55, .6), "tarp_grey": ("cloth", "#8a8e90", .6, .6),
    "bag": ("cloth", "#d8d6cc", .85, 1.0), "strap": ("cloth", "", .7, 1.6),
    "rope": ("rope", "", .85, .03), "rope_white": ("rope", "#d5d0c0", .85, .03), "rope_orange": ("rope", "#d2601f", .8, .02), "rope_green": ("rope", "#2f7257", .8, .015),
    # open work: holes, not faces
    "mesh": ("mesh", "#8f9498", .45, .05), "grating": ("mesh", "#94989b", .45, .034), "net": ("net", "#2e6b52", .8, .045), "net_heap": ("nets", "#3f5f50", .95, .03), "grille": ("grille", "#2a2d30", .5, .025),
    # signs and light
    "sign_yellow": ("plastic", "#efb70f", .35, .7), "sign_red": ("plastic", "#b81f1c", .35, .7), "sign_white": ("plastic", "#ebebe6", .35, .7), "sign_blue": ("plastic", "#1757a0", .35, .7),
    "sign_orange": ("plastic", "#dd6a15", .35, .7), "reflex": ("lens", "#e9ebec", .22, .0), "reflex_red": ("lens", "#c2201b", .22, .0), "ink": ("ink", "#101113", .6, 1.0), "ink_white": ("ink", "#ecece8", .55, 1.0),
    "lens": ("lens", "#e4e6e2", .15, .0), "lens_red": ("lens", "#c4160f", .15, .4), "lens_green": ("lens", "#1f9a3f", .15, .4), "dark": ("plain", "#0b0b0c", .9, 0.0), "glass": ("lens", "#141a1e", .04, 0.0),
    "plastic_clear": ("clear", "#c3cccd", .14, .42),
    # what lies on the ground
    "oil": ("oil", "#0a0908", .22, .85), "tyre_mark": ("mark", "#101010", .8, .55), "puddle": ("puddle", "#0d0e0d", .02, .9), "weed": ("leaf", "#4c6a2a", .7, 0.0), "weed_seed": ("leaf", "#7d6a3a", .9, 0.0),
}
