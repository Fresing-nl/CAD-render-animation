"""Task 0676: the findings as data – one row per picture (or per group of tour sets that look alike) and the ranked
fixes. Read by ``make_page.py`` (the pick page) and quoted in the report.

How sure: "sure" = anyone sees it at a glance next to a photo; "likely" = a trained eye sees it; "maybe" = only in a
crop or side by side.
"""

# id, title, pictures (survey file stems), what gives it away, how sure, likely cause in code, fix codes
BACKGROUNDS = [
    ("COLOR", "Solid colour – what a new import gets (white, the old Soft studio)", ["bg_COLOR"],
     ["Paint washed out: the boom's CAD colour #F9A800 comes out #E0AD70 – a pale, plastic yellow.",
      "Lit from behind the camera: the import's camera looks from the front right, the Soft studio's main light sits "
      "back right, so the faces you see get only the dome's flat light.",
      "Razor-sharp edges: no line of light along any edge – parts look cut from card.",
      "Faint, long, double shadows on the white floor; no clear contact shadow."],
     "sure", "render.apply_quality (AgX, look Medium High Contrast); props.lighting default STUDIO "
     "(world._studio_pixels, key at the back right – core/studio.STUDIO_KEY); no edge rounding in "
     "materials.build_nodes", "V L E"),
    ("TRANSPARENT", "None (transparent)", ["bg_TRANSPARENT"],
     ["As Solid colour (same light) – the same washed paint and sharp edges."], "sure", "as Solid colour", "V L E"),
    ("SKY", "Sky – one click on the background", ["bg_SKY"],
     ["A stop too bright: the yellow boom is nearly white, the base's top a mirror of the sky.",
      "Under the horizon a flat grey plane; the sun's shadow a hard black slab on it.",
      "Nothing gives scale."],
     "sure", "props.exposure stays 0 – only the Outdoor sun look sets −1 (core/studio.look_settings); "
     "world._env_branch's flat ground colour (0638 builds the ground)", "X V"),
    ("HDRI", "360° photo – before a photo is picked", ["bg_HDRI"],
     ["A dark grey void; the machine floats in it.", "Nothing in the picture says 'pick a photo'."],
     "sure", "world._env_branch falls back to the studio picture; no ground (0638 F5)", "–"),
    ("SEA", "Open sea", ["bg_SEA"],
     ["A white foam patch round the machine's foot reads as ice or snow.",
      "A land machine standing on open water."],
     "sure", "the hull foam round every part near the water (surroundings; 0578, 0646)", "–"),
    ("DECK", "Vessel deck", ["bg_DECK"],
     ["Reads as a deck close up; the box hull shows in wide views (0570 F3).",
      "Sun shadows deep blue-black: too little light from the bright sky and the deck into the shade."],
     "likely", "0638 (hull); the Nishita sky's strength 0.08 with a sun 45° high", "V"),
    ("QUAY", "Quayside", ["bg_QUAY"],
     ["The most photo-like of the outdoor ones; the apron empty (0570 F4); shadows deep."], "likely",
     "0638 (moored vessel, land behind)", "V"),
    ("FACTORY", "Clean factory hall", ["bg_FACTORY"],
     ["Good: the used floor (0637) does most of it.", "Flat light from everywhere – no light pools, no lamp "
      "shadows (0570 F1 left out at 1.8 ×)."], "likely", "the hall's see-through walls let the studio light in", "–"),
    ("CNC", "CNC machining hall", ["bg_CNC"], ["As the factory hall; green floor reads well."], "likely",
     "as above", "–"),
    ("ASSEMBLY", "Assembly hall", ["bg_ASSEMBLY"], ["As the factory hall."], "likely", "as above", "–"),
    ("WAREHOUSE", "Warehouse", ["bg_WAREHOUSE"], ["Racks give depth and scale: the best hall."], "maybe", "–", "–"),
    ("PRODUCT", "Look: Product studio", ["look_PRODUCT"],
     ["Better than the default: light from the front left, a soft grey ground.",
      "Paint still pastel; long, smeared shadows from the low main light on the floor."], "likely",
     "AgX; core/studio.DESIGNS PRODUCT main light 32° high", "V E"),
    ("DARK", "Look: Dark studio", ["look_DARK"],
     ["Dramatic and believable; colours keep more depth on black."], "maybe", "–", "E"),
    ("SUN", "Look: Outdoor sun", ["look_SUN"],
     ["Exposure right (−1); the grey plane under the horizon; paint still pale."], "sure",
     "world._env_branch ground (0638); AgX", "V"),
    ("OVERCAST", "Look: Overcast", ["look_OVERCAST"],
     ["Calm and true, but the grey plane to the horizon reads as nothing."], "likely", "as Sky (0638)", "V"),
]

TOUR = [
    ("studio", "Studio sets (Product studio on light grey)",
     ["set_looks", "set_faces", "set_finishes", "set_cutaway", "set_measure", "set_place", "set_copy",
      "set_from_project", "set_paste_across", "set_basics", "set_crane", "set_productvideo", "set_sequence",
      "set_sequenceframe", "set_workshop_crane", "set_tracks", "set_spool", "set_operator", "set_liquid_lab"],
     ["Pastel paint (every yellow and orange).", "Sharp edges everywhere; machined and painted parts differ only "
      "in colour.", "Long smeared shadows behind the models.", "Sequence: a small model far away in the frame (the "
      "set's own camera)."],
     "sure", "AgX; no edge rounding; PRODUCT's main light 32° high", "V E"),
    ("halls", "Hall sets (factory, assembly, warehouse)",
     ["set_decals", "set_cylinder", "set_linkage", "set_waycover", "set_waycover2", "set_hoses", "set_flex_avoid",
      "set_chains", "set_swivel", "set_copies", "set_update", "set_clash", "set_import", "set_leave_out",
      "set_mesh", "set_props", "set_flex_drawn", "set_cables", "set_served"],
     ["The most real of the tour: the used floor and the hall behind give place and scale.",
      "Flat light; edges sharp; paint a little pale."], "likely", "hall light (0570 F1); no edge rounding; AgX",
     "V E"),
    ("mill", "Milling sets (the test mills)",
     ["set_mill", "set_gantry", "set_atc", "set_doublearm", "set_rotary4", "set_rotary5", "set_toolpath",
      "set_tools", "set_marks", "set_air", "set_coolant", "set_liquid", "set_liquid4", "set_liquid5"],
     ["The machine table, the vice and the aluminium workpiece read as matt grey plastic: their CAD greys "
      "(#BFC2C7, #ADB2B8 …) become grey satin paint.", "The tool-mark close-up (marks) is good."], "sure",
     "the sorting rules: a CAD colour without a RAL → paint_satin in that colour (core/rules.py, the built-in rule "
     "set)", "M E V"),
    ("sea", "Sea sets",
     ["set_marine", "set_sea_cable", "set_lay", "set_vessel_work", "set_moving_cable", "set_fine_sea"],
     ["The cut-away shows a cream seabed that glows – brighter than the sea above it.",
      "White foam rings round a box hull / a crane's foot read as snow.", "The sea itself reads well."], "sure",
     "the underwater light and seabed material (Sea lane); hull foam (0578, 0646)", "–"),
    ("yard", "Quay and deck sets (lifting, people, weather, vessel)",
     ["set_lifting", "set_crane_setup", "set_lifting_make", "set_lifting_wrap", "set_people", "set_weather",
      "set_vessel", "set_painted"],
     ["Believable at a glance: sun, sea, concrete, people for scale.", "Deep blue-black shadows; the quay empty."],
     "likely", "sky light into the shade; 0638", "V"),
    ("workshop", "Workshop maker sets",
     ["set_maker", "set_maker_doors"],
     ["The workshop stands in the white studio void: no ground beyond it, no sky – the building is a model on a "
      "table.", "The maker's start view: a tiny machine on an endless grey plane."], "sure",
     "the maker keeps the studio background (Solid colour); a building's outside needs the sky + ground (0639 / "
     "0621f)", "–"),
    ("outdoor", "Outdoor terrain and the house",
     ["set_outdoor", "set_house"],
     ["Terrain: flat green grass with white blotches seen from far above – a game map.",
      "The house: good (trees, bricks, roof)."], "likely", "the terrain's grass look at distance (0627b's "
     "ground_looks)", "–"),
]

# code, title, what it does, cost note, where in the code, who owns that code now
FIXES = [
    ("V", "True paint colours",
     "The picture's colour pipeline: Khronos PBR Neutral instead of AgX with Medium High Contrast. A base colour lit "
     "by about 1.0 comes out as itself; highlights still roll off softly.",
     "1.00 × (a colour setting – no render work)",
     "render.apply_quality (two lines); the video's frames and the queue use the same call",
     "Scene & Render lane"),
    ("L", "The main light on the side the camera sees",
     "A new project is lit by the Product studio (the look made in task 0017 for the app's own cameras – main light "
     "front left) instead of the older Soft studio, whose main light sits behind the import's camera. The background "
     "stays white.",
     "1.00 ×", "props FRSceneSettings.lighting default (a stored enum: new projects only, old ones keep theirs)",
     "Scene & Render lane"),
    ("E", "Edges that catch the light",
     "Every part's material rounds its edges in the shading (Cycles' Bevel node; the mesh stays as it is): a thin "
     "line of light runs along each edge, as on every real part. Measured: 3 mm shows well on the mill set and is "
     "under a pixel on the whole crane at 1280 px (597 of 921,600 pixels changed) – the radius must follow the "
     "picture: about one pixel's width at the model, at least 1 mm.",
     "1.05–1.25 × (3 mm: crane 1.06, factory set 1.18, mill set 1.24)", "materials.build_nodes (one node before the BSDF's normal); "
     "EEVEE ignores it", "Looks lane"),
    ("X", "Sky without the glare",
     "Picking Sky (or a sea / deck / quay background in sun) sets the exposure the Outdoor sun look already uses "
     "(−1), unless the user changed the exposure.",
     "1.00 ×", "the background's update (world / props), core/studio.look_settings", "Scene & Render lane"),
    ("M", "Grey CAD colours on plates and blocks are bare metal",
     "A light neutral grey that the CAD program gave a plate, block or table (no RAL) becomes machined aluminium or "
     "steel instead of grey satin paint. Greys with a RAL stay paint.",
     "1.00 ×", "the built-in sorting rules (core/rules.py, rule_sets) – Import lane", "Import / Looks lane"),
    ("D", "A little depth of field",
     "The import's camera gets the app's own 'A little' blur (the sharp spot on the model's middle).",
     "≈ 1.0 ×", "ops_import.finish_import → cameras.add_camera(blur=…)", "Scene & Render lane"),
]
