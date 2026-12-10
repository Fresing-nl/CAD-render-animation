# task 0645: what reads as fake in each of today's renders (judged by eye on the 1280 px pictures); read by make_page.py
NOTES.update({
    ("mill", "factory_yard"): "Convincing. Paving a little large for the mill (the photo's point sits 0.9 m below "
                              "its floor – fault F1, so the ground acts as if shot from 2.6 m).",
    ("crane", "factory_yard"): "The sand patch in front is smeared into streaks; the orange crates are laid flat on "
                               "the ground as long red wedges; the crane stands on sand, not on the path (F1).",
    ("at100", "factory_yard"): "Falls apart: the whole foreground is radial streaks (the camera is 56 m out, the "
                               "photo's ground is 1–3 m a pixel there). Crates and trees on the dome look right.",
    ("mill", "docklands_02"): "Convincing – cobbles, the rail in the quay, the water behind. Cobbles a bit coarse (F1).",
    ("crane", "docklands_02"): "Good from mid-ground back; the pale slabs in front are smeared; a lamp post's "
                               "foot is a dark streak towards the camera.",
    ("at100", "docklands_02"): "The quay in front is streaks; the buildings over the water are right and level.",
    ("mill", "abandoned_parking"): "Convincing; cracks and weeds read as ground. Shadow soft and in the right place.",
    ("crane", "abandoned_parking"): "Front third smeared radially (looks like motion blur); grass tufts near the "
                                    "camera become long streaks.",
    ("at100", "abandoned_parking"): "Foreground streaks; the horizon and trees fine – the crane looks pasted at "
                                    "the end of a blurred runway.",
    ("mill", "mall_parking_lot"): "Good. Bay lines look wide for the mill: the photo was taken nearer 1.5 m than "
                                  "1.7 m (measured, section 4 F) and F1 adds 0.9 m.",
    ("crane", "mall_parking_lot"): "The best crane picture: plain asphalt hides the stretch; the lines bend a "
                                   "little towards the camera.",
    ("at100", "mall_parking_lot"): "Holds up best of the AT-100 pictures – an even, featureless ground shows no "
                                   "smear; the lines in front are stretched.",
    ("mill", "urban_street_02"): "Good, but the bollards on the left lie on the pavement as black diagonal "
                                 "stripes (upright things close to the photo's point).",
    ("crane", "urban_street_02"): "Dark streaks in the front right; bollards smeared; bins far back stand fine.",
    ("at100", "urban_street_02"): "Falls apart: street in front all streaks; the crane is taller than the "
                                  "houses beside it in a narrow street – a scale the photo cannot carry.",
    ("mill", "autumn_field"): "Acceptable: the grass under it is flat (a photo), the mill sits ON the grass "
                              "instead of in it.",
    ("crane", "autumn_field"): "The grass in front is smeared like motion blur; the base floats on top of the grass.",
    ("at100", "autumn_field"): "Foreground streaks in green and brown; horizon fine.",
    ("mill", "hangar_interior"): "The planes close by are laid on the floor: a propeller and wings as diagonal "
                                 "stripes round the mill.",
    ("crane", "hangar_interior"): "Planes smeared over the floor, white streaks; indoors everything is close – the "
                                  "hardest case.",
    ("at100", "hangar_interior"): "Wrong in every way: the floor in front burns out white (ground colour up to 4× "
                                  "brighter than a real floor – fault F2) and a 36 m crane in a 12 m high hangar.",
    ("mill", "learner_park"): "Good; dusk light flat but believable.",
    ("crane", "learner_park"): "Good from the base back; the bay lines in front bend slightly.",
    ("at100", "learner_park"): "Foreground streaks (a white line becomes a fan of stripes).",
})
