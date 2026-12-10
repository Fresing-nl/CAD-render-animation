"""Task 0596: two INVENTED machines as part lists – no geometry, no one's real model – each part with what its STEP file
would carry and the look the real machine has (the "truth" a photo of it would show).

Names are written in the styles real STEP files have: plain English, Dutch, German, standard parts, profile sizes, and
names that say nothing ("Part47"). The STEP side is a designer's usual half-finished state: some parts coloured right,
some left without a colour, some given the colour of the weldment they sit in (a grating painted like the frame), some
an Inventor material name.

A row: (name, assembly, copies, STEP colour '#RRGGBB' or '', STEP material or '', truth class, truth colour or '')
Truth classes are listed in ``bench_materials.CLASS_OF`` (paint, plastic, rubber, bright, stainless, galv, zinc, black,
chrome, aluminium, clear, wood, bare).
"""

B5010, B5015, Y1003, G7035, K9005, A7016, R3020 = "#13447C", "#2874B2", "#F9A800", "#CBD0CC", "#0A0A0D", "#373F43", \
    "#C1121C"

# ------------------------------------------------------------------------------------------------ A: a hydraulic skid
SKID_WORDS = ("RAL 5010 frame, hot-dip galvanised platform and grating, yellow RAL 1003 handrails, stainless covers, "
              "black rubber hoses")
SKID = [
    # the frame: RAL 5010 on the real machine
    ("SKID BASE FRAME", "SKID-FRAME.ASM", 1, B5010, "Steel, Mild", "paint", B5010),
    ("HEA200 L=4000", "SKID-FRAME.ASM", 2, B5010, "S355J2", "paint", B5010),
    ("HEA200 L=2400", "SKID-FRAME.ASM", 3, "", "S355J2", "paint", B5010),
    ("UNP120 crossmember", "SKID-FRAME.ASM", 4, B5010, "", "paint", B5010),
    ("Lifting lug 20t", "SKID-FRAME.ASM", 4, B5010, "", "paint", B5010),
    ("Gusset plate 10mm", "SKID-FRAME.ASM", 8, "", "Steel, Mild", "paint", B5010),
    ("Onderstel balk", "SKID-FRAME.ASM", 2, "", "", "paint", B5010),
    ("Rahmen Quertraeger", "SKID-FRAME.ASM", 2, "", "", "paint", B5010),
    ("Part47", "SKID-FRAME.ASM", 2, B5010, "", "paint", B5010),
    ("Forklift pocket", "SKID-FRAME.ASM", 2, B5010, "", "paint", B5010),
    ("OIL TANK 400L", "HPU.ASM", 1, B5010, "Steel, Mild", "paint", B5010),
    # the platform: hot-dip galvanised
    ("GRATING 30x3 MW34x38", "PLATFORM.ASM", 6, B5010, "Steel, Mild", "galv", ""),
    ("Roosterplaat 1000x800", "PLATFORM.ASM", 2, "", "", "galv", ""),
    ("Kickplate 100x4", "PLATFORM.ASM", 4, "", "Galvanized", "galv", ""),
    ("Grating clip", "PLATFORM.ASM", 24, "", "", "galv", ""),
    ("Platform stringer UNP140", "PLATFORM.ASM", 2, B5010, "", "galv", ""),
    # handrails: RAL 1003
    ("HANDRAIL POST", "HANDRAIL.ASM", 8, "", "Steel, Mild", "paint", Y1003),
    ("Handrail tube D42.4", "HANDRAIL.ASM", 4, "", "", "paint", Y1003),
    ("Knee rail D33.7", "HANDRAIL.ASM", 4, "", "", "paint", Y1003),
    ("Leuning hoek", "HANDRAIL.ASM", 2, "", "", "paint", Y1003),
    ("Toe board", "HANDRAIL.ASM", 4, Y1003, "", "paint", Y1003),
    ("Self-closing gate", "HANDRAIL.ASM", 1, "", "", "paint", Y1003),
    # covers: stainless
    ("COVER MOTOR", "COVERS.ASM", 1, G7035, "Steel, Mild", "stainless", ""),
    ("Afdekkap pomp", "COVERS.ASM", 1, "", "", "stainless", ""),
    ("Abdeckblech links", "COVERS.ASM", 1, "", "", "stainless", ""),
    ("Abdeckblech rechts", "COVERS.ASM", 1, "", "", "stainless", ""),
    ("Inspection hatch", "COVERS.ASM", 2, "", "", "stainless", ""),
    ("Cover plate 2mm RVS", "COVERS.ASM", 2, "", "", "stainless", ""),
    # hoses and their fittings
    ('HOSE 1/2" 2SN L=1200', "HOSES.ASM", 4, "", "Rubber", "rubber", ""),
    ("Hydraulic hose DN16", "HOSES.ASM", 2, "", "", "rubber", ""),
    ("Slang retour", "HOSES.ASM", 2, "", "", "rubber", ""),
    ("Schlauchleitung", "HOSES.ASM", 2, "", "", "rubber", ""),
    ("Hose fitting DKOL 16L", "HOSES.ASM", 8, "", "", "zinc", ""),
    # the power unit
    ("ELECTRIC MOTOR 37kW IE3", "HPU.ASM", 1, "", "", "paint", A7016),
    ("Axial piston pump 71cc", "HPU.ASM", 1, "", "", "paint", K9005),
    ("Bell housing", "HPU.ASM", 1, "", "", "aluminium", ""),
    ("Coupling half", "HPU.ASM", 2, "", "", "bright", ""),
    ("Directional valve NG10", "HPU.ASM", 3, "", "", "paint", K9005),
    ("Valve manifold block", "HPU.ASM", 1, "", "Aluminum 6061", "aluminium", ""),
    ("Return filter", "HPU.ASM", 1, "", "", "paint", K9005),
    ("Pressure gauge D63", "HPU.ASM", 2, "", "", "stainless", ""),
    ("Electric cabinet 600x600", "HPU.ASM", 1, "", "", "paint", G7035),
    ("Cable gland M25", "HPU.ASM", 6, "", "", "plastic", K9005),
    # the lift cylinder of the hinged ramp
    ("HYDRAULIC CYLINDER BARREL", "RAMP.ASM", 1, "#1A1A1A", "", "paint", K9005),
    ("PISTON ROD D50", "RAMP.ASM", 1, "", "", "chrome", ""),
    ("Clevis pin D40", "RAMP.ASM", 2, "", "", "bright", ""),
    ("Ramp plate", "RAMP.ASM", 1, B5010, "", "galv", ""),
    # standard parts and small parts
    ("ISO 4017 M16 x 50 - 8.8 HDG", "SKID.ASM", 48, "", "", "galv", ""),
    ("ISO 4032 M16 - 8 HDG", "SKID.ASM", 48, "", "", "galv", ""),
    ("DIN 125 A 17 HDG", "SKID.ASM", 48, "", "", "galv", ""),
    ("ISO 4762 M10 x 30 - A4-70", "COVERS.ASM", 24, "", "", "stainless", ""),
    ("ISO 4762 M8 x 20", "HPU.ASM", 16, "", "", "zinc", ""),
    ("Rubber buffer D80", "SKID-FRAME.ASM", 4, "", "", "rubber", ""),
    ("Nameplate", "SKID-FRAME.ASM", 1, "", "", "aluminium", ""),
    ("Part112", "HPU.ASM", 1, "", "", "bright", ""),
]

# ----------------------------------------------------------------------------------------------- B: a CNC router
ROUTER_WORDS = ("light grey RAL 7035 bed and covers, the gantry in RAL 5015 sky blue, clear anodised aluminium profiles "
                "and table, black bellows and energy chains, polycarbonate windows")
ROUTER = [
    ("MACHINE BED WELDMENT", "BED.ASM", 1, G7035, "Steel, Mild", "paint", G7035),
    ("Bed side member", "BED.ASM", 2, "", "", "paint", G7035),
    ("Stand leg", "BED.ASM", 4, G7035, "", "paint", G7035),
    ("Levelling foot M20", "BED.ASM", 4, "", "", "zinc", ""),
    ("GANTRY BEAM", "GANTRY.ASM", 1, B5015, "", "paint", B5015),
    ("Gantry side plate L", "GANTRY.ASM", 1, B5015, "", "paint", B5015),
    ("Gantry side plate R", "GANTRY.ASM", 1, "", "Aluminum 6061", "paint", B5015),
    ("Portal Traverse", "GANTRY.ASM", 1, "", "", "paint", B5015),
    ("Hood Z axis", "Z.ASM", 1, B5015, "", "paint", B5015),
    ("Profile 45x90 L=1500", "BED.ASM", 4, "", "Aluminum 6061", "aluminium", ""),
    ("Profiel 45x45 L=800", "BED.ASM", 6, "", "", "aluminium", ""),
    ("Nutenprofil 40x80", "GANTRY.ASM", 2, "", "", "aluminium", ""),
    ("T-SLOT TABLE 1500x1000", "BED.ASM", 1, "", "Aluminum 6061", "aluminium", ""),
    ("Spoilboard MDF", "BED.ASM", 1, "", "", "wood", ""),
    ("LINEAR RAIL 25 L=1600", "BED.ASM", 2, "", "", "bright", ""),
    ("Guide block 25", "GANTRY.ASM", 8, "", "", "bright", ""),
    ("BALL SCREW 2510", "Z.ASM", 3, "", "", "bright", ""),
    ("Rack m2 L=1000", "BED.ASM", 2, "", "", "bright", ""),
    ("Pinion m2 z20", "GANTRY.ASM", 2, "", "", "bright", ""),
    ("SERVO MOTOR 750W", "GANTRY.ASM", 4, "", "", "paint", K9005),
    ("Planetary gearbox i=10", "GANTRY.ASM", 2, "", "", "paint", K9005),
    ("SPINDLE 2.2kW ER20", "Z.ASM", 1, "", "", "stainless", ""),
    ("Spindle clamp", "Z.ASM", 1, "", "", "aluminium", ""),
    ("Collet nut ER20", "Z.ASM", 1, "", "", "bright", ""),
    ("Endmill D6", "Z.ASM", 1, "", "", "bright", ""),
    ("Faltenbalg X", "BED.ASM", 2, "", "", "rubber", ""),
    ("Bellows Y", "GANTRY.ASM", 2, "", "", "rubber", ""),
    ("Energy chain 25x38", "CABLES.ASM", 3, "", "", "plastic", K9005),
    ("Kabelrups", "CABLES.ASM", 1, "", "", "plastic", K9005),
    ("Cover sheet front", "BED.ASM", 1, G7035, "", "paint", G7035),
    ("Afdekplaat achter", "BED.ASM", 1, "", "", "paint", G7035),
    ("Window PC 4mm", "GUARD.ASM", 2, "", "Polycarbonate", "clear", ""),
    ("Control box", "BED.ASM", 1, G7035, "", "paint", G7035),
    ("Emergency stop", "BED.ASM", 1, "", "", "plastic", R3020),
    ("Proximity sensor M12", "BED.ASM", 6, "", "", "stainless", ""),
    ("ISO 4762 M8 x 25 - 12.9", "ROUTER.ASM", 120, "", "", "black", ""),
    ("ISO 7380 M6 x 12 - 10.9", "ROUTER.ASM", 60, "", "", "black", ""),
    ("T-nut M8", "ROUTER.ASM", 60, "", "", "zinc", ""),
    ("DIN 125 A 8.4", "ROUTER.ASM", 80, "", "", "zinc", ""),
    ("Part23", "GANTRY.ASM", 2, "", "", "aluminium", ""),
    ("Bracket 012", "BED.ASM", 4, G7035, "", "paint", G7035),
]

MACHINES = {"skid": (SKID, SKID_WORDS), "router": (ROUTER, ROUTER_WORDS)}
