"""The words of the page (task 0889a); ``tools/spmt_page.py`` makes index.html from them."""
from spmt_page import table

TITLE = "The modular transporter: does it look right?"
LEAD = ("<p>Your picture rebuilt, then every part up close. Tick what is good, write a remark where it is not, press <b>Copy my answer</b> at the bottom and paste the line in the chat. Click a picture to see it large.</p>"
        "<p>Nothing is in the app yet. It goes in after your OK.</p>")

PARTS = [
    ("your-picture", "Your picture, rebuilt", "Two rows of 20 lines side by side, a power pack at the end of each, a made-up ship's bow of 12.6 m on blue steel. Judge only the orange transporters: "
     "beams, stools, chains, ship, men and yard are plain stand-ins for this picture. Real beams and stools you can choose come in 0889d.",
     [("proof1", "The same corner as on your photo"), ("proof2", "Along the front, a man of 1.75 m beside it"), ("proof3", "The power packs"), ("proofgrey1", "Shape only, no colours")], 2, ""),
    ("module", "One set of six lines", "8.4 m of bed, 2.43 m wide, 13.3 m long with its power pack. Every pair of wheels turns by itself.",
     [("module_corner", "Six lines and the large power pack"), ("module_side", "From the side"), ("module_top", "The deck: closed over the wheels, open between"), ("four_corner", "Four lines: the smallest usual set")], 2, ""),
    ("pair", "The pair of wheels", "Turntable under the bed, bent arm, hinge, swing arm, cylinder, two tyres that lean along with the ground.",
     [("module_pair", "In colour"), ("grey_pair", "Shape only"), ("module_under", "From below")], 3, ""),
    ("coupling", "The end and the coupling", "Three plates and a pin with its own cylinder; the next module has two plates that fit between them. The caps are the quick couplings for oil.",
     [("module_coupling", "In colour"), ("grey_coupling", "Shape only")], 2, ""),
    ("pack", "The power pack", "Diesel, pumps and oil tank. The large one drives 25 lines, the small one 12. It hangs at the rear, in front, at both ends, or stands on the bed.",
     [("module_pack", "Hanging at the end"), ("grey_pack", "Shape only"), ("onbed_cam1", "Standing on the bed")], 3, ""),
    ("levels", "Close by and from a distance", "The app shows the lighter one (Normal) by default and the full one close to the camera.",
     [("module_corner", "Close-up"), ("near_corner", "Normal"), ("grey_pair", "Close-up, shape only"), ("near_pair", "Normal, at a distance where you never see it")], 2, ""),
    ("wheels", "Where the wheels point", "Straight, a bend, crosswise and turning on the spot; at an angle works too. You choose it from a list; driving a path comes in 0889c. The lower row is seen from above with the bed taken away.",
     [(f"{k}_{w}_cam1", says) for k in ("wheels", "under") for w, says in (("straight", "Straight on"), ("left", "A bend of 14 m"), ("cross", "Crosswise"), ("spot", "On the spot"))], 4, ""),
    ("height", "The bed low and high", "From 1.15 to 1.85 m. The arms fold as the real ones do, the tyres stay on the ground.", [("low_cam1", "1.15 m"), ("high_cam1", "1.85 m")], 2, ""),
    ("rows", "4, 20 and 60 lines", "Up to 100 lines in a row and up to four rows side by side. Long rows bring as many power packs as they need.",
     [("row4_cam1", "4 lines"), ("row20_cam1", "20 lines"), ("row60_cam1", "60 lines, power packs at both ends and on the bed")], 1, ""),
    ("kinds", "Five kinds of module", "Real sizes from the makers' sheets.",
     [("kind_normal_cam1", "Normal"), ("kind_light_cam1", "Light"), ("kind_heavy_cam1", "Heavy"), ("kind_wide_cam1", "Wide and low, small twin tyres"), ("kind_wide_single_cam1", "Wide, large tyres")], 3,
     table(["Kind", "Bed wide", "Line to line", "Bed height", "Carries a line"],
           [["Normal", "2.43 m", "1.40 m", "1.15 – 1.85 m", "48.8 t"], ["Light", "2.43 m", "1.40 m", "1.18 – 1.83 m", "40 t"], ["Heavy", "2.43 m", "1.60 m", "1.17 – 1.87 m", "60 t"],
            ["Wide and low", "3.00 m", "1.50 m", "0.92 – 1.52 m", "45 t"], ["Wide, large tyres", "3.00 m", "1.50 m", "1.13 – 1.78 m", "48.4 t"]])),
    ("more", "Side by side, spacer, marks, wear", "All of these are choices.",
     [("two_cam1", "Two rows coupled"), ("half_cam1", "One and a half wide"), ("spacer_cam1", "A spacer between two modules"), ("marks_cam1", "Flags, wide-load boards, beacons, night lamps"), ("worn_cam1", "Used for years")], 3,
     "<h3>What you can choose</h3>" + table(["Choice", "What there is"], [
         ["Modules", "2, 3, 4, 5, 6 and 8 lines; 2 to 100 lines in a row"], ["Side by side", "1 to 4 rows, coupled or 0.2 to 12 m apart; one and a half wide"], ["Spacer", "3 to 9 m, between two modules"],
         ["Power packs", "Large or small, how many, rear, front, both ends or on the bed"], ["Bed height", "The whole stroke, in steps of 25 mm"], ["Wheels", "Straight, bend left or right, at an angle, crosswise, on the spot"],
         ["Marks", "Line numbers, flags, boards, beacons, night lamps"], ["Look", "Any RAL colour, arms dark or in the same colour, clean to dirty, new to worn"]])
     + "<h3>What does not fit is said in a sentence</h3>" + table(["You choose", "The app says"], [
         ["60 lines, one large power pack", "1 power pack of this size drives 25 lines; 60 lines need 3"], ["A spacer at the end", "A spacer stands between two modules"],
         ["Modules of 6 lines, but 7 lines", "The modules chosen have 6 lines together, not 7"], ["On the spot with the bed at its highest", "Turning on the spot the wheels of line 1 touch at this bed height"]])),
]

DIFFERENCES = [
    ["Too thin at the side: bare black between the wheels", "Orange plates with a bracket for a chain between every two wheels"],
    ["The power pack sat straight against the bed", "It starts 0.55 m further back, with a pin, two arms and twelve thick hoses between"],
    ["Its rear end rose too much and was mostly empty", "Nearly level, the cooler's grille fills the end, a box with switches beside it"],
    ["Tyre blocks too coarse", "26 blocks round the tyre in two rows, narrow grooves, a closed shoulder"],
    ["Too little to see behind the wheels", "Valve blocks with handles and hoses at every line"],
    ["The plates of the coupling were half covered", "The orange wedge ends above them and is open in the middle"],
    ["No hoses between two coupled modules", "Six loops on each side at every joint"],
    ["The deck too open and too smooth", "Smaller openings, seams between the plates, scratches when used"],
    ["Wheels too flat and bright", "Deeper dish, larger hub, nuts closer in"],
    ["The small cylinder of the pin too small", "Kept: larger it would touch the first wheels when they turn"],
    ["Line numbers like a digital clock", "Bold painted figures"],
    ["Slats of the grilles did not fill their frames, daylight through the pack", "Both gone"],
]

END = ('<section class="end"><h2>Beside the real ones</h2><p>The pictures of real ones are not on this page: they belong to their makers. Here they are:</p><ul>'
       '<li><a href="https://www.tii-group.com/tii-scheuerle/our-solutions/spmt/scheuerle-spmt">Scheuerle SPMT</a></li>'
       '<li><a href="https://www.goldhofer.com/fileadmin/downloads/BRO_TT/EN/BRO_PST_EN.pdf">Goldhofer PST (PDF)</a></li>'
       '<li><a href="https://www.cometto.com/products/modular-systems/spmt-self-propelled-modular-transporter/">Cometto SPMT</a></li></ul>'
       "<h2>Compared three times</h2><p>Ours beside photos from the same corner. The last time by someone who did not build it:</p>" + table(["Difference", "Now"], DIFFERENCES) + "</section>")
