"""Task 0597: the pick page's sections that come from the round-1 re-run, travelling vessels, driving, floaters and
the shore (the pieces R, T, F and S of the task file's Design). `make_page.py` puts them in order."""

from page_frame import fig, pics, table, ul, video

MACHINE = ("All times: the 4-core web machine without a graphics card, one core unless said, shared with other "
           "helpers (medians; they swing 15–20 %). Nothing here was measured on your PC.")


def round1():
    rows = [
        ["Vessel kinds: how deep each floats (9 kinds)", "0.9–1.8 s per hull, one time", "the same depths to the "
         "millimetre, 0.9–2.2 s", "Nothing. Two faults found in 0312's reader on a real imported ship (below)."],
        ["The public ship as a test hull", "not tried", "hull alone: 16,700 t, waterline within 1.2 cm. "
         "As imported (6 hull parts): 0312's way puts the waterline 1.6 m too high",
         "Count ray crossings by their direction (in / out): within 2 cm on the imported ship."],
        ["Driving model: cost", "0.10 ms per simulated second", "0.10 ms", "Nothing."],
        ["A driven line made editable (CTV, 80 s)", "19 path points, 15 speed keys, 6 crab keys; within 0.82 m",
         "the same", "The curve changes with 0598's pick (one smooth curve for cars and vessels) – fine for vessels."],
        ["Following a drawn S-bend", "tug 199 s, PSV 296 s, CTV 113 s; mean 4.4 / 21.1 / 7.4 m off the line",
         "the same with 0312's pilot; new pilot: 3.2 / 10.8 / 1.5 m", "The pilot now steers the course over the "
         "ground, so a current is handled."],
        ["Bow of a CTV pushed onto a turbine: water moves under it (Bft 3 / 4 / 5)", "0.40 / 1.46 / 2.70 m",
         "0.35 / 1.59 / 2.79 m on today's 64 waves as drawn; North Sea type 3.6 m, Baltic 2.3 m, Atlantic swell "
         "3.7 m, Storm 8.4 m", "The ocean types are rougher than \"Bft 4\": a push-on needs a slip rule above ~1.5 m."],
        ["Floating container hit by a tug (Bft 4)", "first hit 0.63 m/s, roll up to 28.9°",
         "first hit 1.27 m/s, roll up to 32.5° with 0312's damping", "Roll damping calibrated (section 5): "
         "±11° instead of ±20° (2σ)."],
        ["Floaters: cost", "1.2 ms per floater per frame, one at a time", "1.4 ms one at a time; **batched 0.6 ms**",
         "All floaters solved together; 100 floaters 60 ms a frame, at Build only."],
        ["Reading the sea under a floater", "28 plain sines", "today's sea is drawn with its crests pushed "
         "forward: plain sines are 6 cm off on average (62 cm worst) on the North Sea, 34 cm (2.2 m) in a Storm",
         "Read the water as drawn. A fast way per body: 0.1 mm off on average for a 6 m container."],
        ["Shore: 0312's tables per wave", "fitted its 28 waves", "**do not fit unchanged**: a wave's own rate "
         "includes the current (period up to 26 % off on the North Sea, 31 % on Shallow coast)",
         "Take the current out of each wave's rate first; then the tables fit."],
        ["Shore: straight beach only", "tables per depth", "curved coast by wave rays: works (section 6)",
         "Rays replace the tables; the straight-beach tables stay as the test."],
        ["Vessel motion on waves", "one period per wave, deep water", "0403's design (on its prep branch) "
         "already does the standing vessel on the 64 waves", "This study only adds sailing: the waves a vessel meets "
         "(section 3)."],
        ["Wake", "today's band straight aft, 0312 asked for more", "your note of 29 Nov", "Section 1: the wake round 2."],
    ]
    rows = [[_b(c) for c in r] for r in rows]
    return ("<h2 id='round1'>2. Round 1 (0312, 23 Nov) on today's sea</h2>"
            "<p>0312's measurements were run again on today's app. What still holds, and what changes:</p>"
            + table(["What", "0312 (23 Nov)", "Today", "What changes in the design"], rows)
            + "<p class='d'>%s</p>" % MACHINE)


def _b(s):
    out, on = "", False
    for part in s.split("**"):
        out += ("<b>%s</b>" % part) if on else part
        on = not on
    return out


def travel():
    far = table(["Sea", "100 m", "300 m", "600 m", "1,000 m"], [
        ["North Sea (Hs 2.0 m)", "0.2 px", "4.8 px (0.58 m)", "2.6 px", "1.5 px"],
        ["Atlantic swell (Hs 2.8 m)", "0.1 px", "13.8 px (1.66 m)", "7.4 px", "4.5 px"],
        ["Storm (Hs 6.5 m)", "0.2 px", "31 px (3.8 m)", "17 px", "10 px"]])
    cost = table(["What", "Small scene (200 parts)", "Stress model (11,228 parts)"], [
        ["Today's rig (sines, one vessel)", "0.6–1.0 ms per frame", "126 ms per frame"],
        ["Travelling vessel, keys on every frame", "0.6–1.0 ms", "128 ms"],
        ["Travelling vessel, thinned keys", "0.6–1.0 ms", "127 ms"],
        ["3 vessels, thinned keys", "1.0–1.8 ms", "135–151 ms (within the swing of the shared machine)"],
        ["Build of one vessel's motion + keys", "0.05 s for 60 s", "0.6 s for 10 min"]])
    return (
        "<h2 id='travel'>3. Vessels that really travel</h2>"
        "<p>Today the vessel stands still and the water moves past (\"Ahead 10 kn\"). The prototype moves the vessel "
        "through the sea along a line and works out her heave, roll and pitch from the waves she <b>meets</b>: sailing "
        "into the waves they come faster, running with them slower. It is built on 0403's design (same hull numbers, "
        "same roll damping) – at 0 knots it gives exactly 0403's motion.</p>"
        + pics(fig("img/encounter.png", "The same sea feels different with speed and heading (prototype numbers, "
                   "124 m ship and a 64 m vessel, 10 minutes each).", "w"))
        + ul([
            "North Sea type: the time between waves felt on board is 7.5 s standing, <b>6.4 s</b> sailing into them at "
            "12 kn, <b>10.1 s</b> with them from behind. Atlantic swell: 12.3 s → 9.6 s ahead, 16.1 s from behind.",
            "Most roll comes where that time nears the ship's own roll time (11 s): Storm 12.9° at 6 kn with the waves "
            "on the stern quarter, against 9.8° standing still. A head sea at speed rolls less (Storm 5.8° → 2.7°).",
            "Checked against the exact formula on 3 ocean types × 4 speeds × 5 headings: within 0.02 % (the "
            "independent checker, on its own waves: within 0.11 %). A 90° turn has "
            "no jump.",
            "<b>Keys at Build, nothing in Python at playback</b>: 6 keyed channels per vessel. Every frame = 9,006 "
            "keys a minute; thinned to 1 mm / 0.01° = <b>about 650 a minute</b> (4,600 for 10 minutes).",
            "Fast boats that plane (RIB, CTV above ~20 kn) do not follow this model – they get a trim-by-speed table "
            "(typical values, not measured) and are flagged."])
        + "<h3>Cost while playing</h3>" + cost
        + "<p class='d'>On the stress model the time is Blender moving 11,000 parts at all – the kind of rig makes no "
          "difference. " + MACHINE + "</p>"
        + "<h3>A vessel far from the camera</h3>"
        "<p>Since 0405 the fine sea is drawn round the camera; far away the water is flat. A vessel out there still "
        "moves on all 64 waves, so hull and drawn water do not match. The gap at 2560 px with a 35 mm lens:</p>" + far
        + pics(fig("img/far_vessel.png", "The gap between a far vessel's hull and the water drawn under her.", "w"))
        + "<p>Cure tried: draw the waves out to the farthest floating vessel (+6–23 % sea points). 300 m then drops "
          "under 1 px; a Storm keeps 5–7 px from 600 m on. For that case: a far vessel moves only on the waves drawn "
          "under her (no gap, calmer motion) – choice 3 below.</p>"
        + "<h3>Several vessels, and 0578's foam</h3>"
        + ul([
            "Today there is one vessel per scene (one rig, one set of settings). Several vessels = a list of vessels, "
            "each with its model, kind, size, roll time and its drawn or driven line. The sea, the ocean type and the "
            "water level stay per scene.",
            "0578's foam outline (one per floating model) is measured once at rest and follows the one vessel rig: "
            "it cannot follow a turn or a second vessel. A travelling vessel needs its outline tied to her own place "
            "and heading (not her roll)."]))


def drive():
    crab = table(["Vessel, speed", "Crab angle measured", "Expected", "Speed over the ground"], [
        ["CTV, 10 kn", "6.65°", "6.65°", "exactly as asked"], ["PSV, 8 kn", "8.30°", "8.29°", "exactly as asked"],
        ["Tug, 6 kn", "11.00°", "11.00°", "exactly as asked"], ["CTV, 1 kn", "49.4°", "49.4°", "exactly as asked"]])
    return (
        "<h2 id='drive'>4. Driving and paths – one tool with the vehicles (0598)</h2>"
        "<p>Study 0598 owns the one drive / path tool for cars, trucks, cranes on wheels and vessels. Its interface "
        "note was on <code>main</code> in time; the vessel was built <b>behind it</b> – no second recorder. 51 tests "
        "pass.</p>"
        + ul([
            "Keys as you asked in 0312: a speed lever that <b>stays</b> where you leave it, a helm that <b>returns</b> "
            "(in 1 s), sideways and spin for vessels with thrusters, <b>Space = stop and hold</b>.",
            "Turning circle and stopping distance come out as the vessel kind says (within 0.001 % and 2 %). A ship "
            "left to coast takes 7–22 ship lengths to stop (a PSV 25 minutes); a crash stop 1–5 lengths. Astern she "
            "makes about half her speed ahead.",
            "Hold (DP) keeps her on the spot in a head current of 1 m/s (0.00 m off after 10 minutes). From the side "
            "the kinds' thrusters hold 0.7–1.0 kn; above that she drifts and the tool says \"cannot hold\". "
            "(Real DP vessels hold more – the kinds' side-thrust numbers need raising.)",
            "A drawn path is followed with the real line beside it. S-bend, mean distance off the drawn line: tug "
            "3.2 m, CTV 1.5 m, PSV 10.8 m (a 90 m ship cannot take a bend tighter than her turning circle – the tool "
            "says so and slows her down).",
            "<b>A current</b> (0.6 m/s across): the vessel crabs by herself, stays on the line and keeps the speed "
            "asked. A path she cannot sail against the current is refused with a plain line."])
        + crab
        + pics(fig("img/drive_path.png", "A drawn S-bend and the line each vessel really sails.", "h"),
               fig("img/current_crab.png", "A cross current: the bow points up-current, the vessel stays on the line.", "h"))
        + ul([
            "The point of the vessel that follows the line: <b>the pivot point</b> (3/8 of her length from the bow) "
            "instead of midship – her heading then follows the path better (CTV 1.4° off instead of 2.8°).",
            "The curve: a vessel hardly feels the jumps the old curve (the camera path's) has, but the speed planner "
            "does (a CTV was slowed to 13.7 kn instead of 20). One smooth curve for cars and vessels is right.",
            "16 points where the interface does not fit a vessel yet are listed for the lead (\"For the lead\"): "
            "wind, the current in the live drive, pushing on at a turbine, towing a barge, DP hold.",
            "<b>The independent check found seven faults in the first version</b> (letting go of the lever stopped a "
            "15,000 t ship faster than full astern; a RIB made 55 kn astern; hold lost a current; a doubled path "
            "point crashed). All seven are fixed and have tests."])
        + "<p class='d'>Live driving costs 0.2–0.6 ms per simulated second. " + MACHINE + "</p>")


def floaters():
    cost = table(["Floaters", "Fast way (ms per frame)", "Exact at every point (ms per frame)"], [
        ["1", "1.9", "2.2"], ["10", "6.8", "11.0"], ["100", "60", "103"], ["1,000", "620", "1,238"]])
    roll = table(["Sea", "0312's damping", "Calibrated ★", "Stronger"], [
        ["Bft 4 (today's sea)", "±20° (largest 37°)", "±11° (largest 19°)", "±9° (largest 17°)"],
        ["North Sea type", "±23° (largest 45°)", "±14° (largest 25°)", "±11° (largest 19°)"]])
    drift = table(["On the North Sea type, no wind, no current", "First version", "After the fix", "Should be about"], [
        ["Container (10 t inside)", "0.55 m/s", "0.28 m/s", "under 0.15 m/s – still too fast"],
        ["Buoy", "0.35 m/s", "0.15 m/s", "0.07 m/s"],
        ["Pallet", "0.04 m/s", "0.02 m/s", "0.07 m/s – now too slow"]])
    return (
        "<h2 id='floaters'>5. Anything floats and can be hit</h2>"
        "<p>Containers, pallets, buoys, a person in a life jacket: each floats at its own depth, rides the waves as "
        "drawn, drifts with wind and current and can be hit by a vessel or by another floater. All floaters are now "
        "solved <b>together</b>. 16 tests pass.</p>"
        + pics(fig("img/roll_before_after.png", "A 20 ft container with 10 t inside on the waves, 20 minutes: "
                   "0312's damping and the calibrated one.", "w"))
        + "<p><b>Why 0312's container rolled ±29°:</b> its own roll time (3.7 s) lies next to the waves' (5 s) and "
          "the damping was too weak for a box with sharp edges. The calibrated damping adds the eddies a box's edges "
          "make (they grow with the roll). Roll, 2σ over 20 minutes, two different seas of each kind (they agree "
          "within 1°):</p>" + roll
        + "<h3>Cost, batched (at Build only – playback reads keys)</h3>" + cost
        + pics(fig("img/cost.png", "Cost per frame against the number of floaters.", "h"),
               fig("img/hit.png", "A tug glances a container.", "h"),
               fig("img/drift.png", "Drift on the North Sea type, by cause.", "h"))
        + ul([
            "<b>0.6 ms per floater per frame</b> batched (0312: 1.2 ms one at a time). 94–98 % of the time is "
            "reading the water. The fast way reads the water within 0.1 mm on average (3 mm worst) for a container; "
            "bodies longer than 10 m are read exactly.",
            "Hits: tug against container first at 1.7 m/s (0312: 0.63 – its tug started further away); floater "
            "against floater keeps the momentum (36 hits among 60 floaters, error 5e-17). A tug passing 25 m off at "
            "10 kn rocks a container 7.5° with her own waves.",
            "Keys: a 60 s Build leaves about 2,780 keys per floater at 1 mm / 0.1° (a quarter of every-frame keys); "
            "100 floaters = 20 MB in the project. At 5 mm / 0.5°: about 1,120 keys. (Counted before the fix below.)"])
        + "<h3>Found by the independent check: things drifted far too fast</h3>"
        "<p>A container drifted 330 m in 10 minutes with no wind and no current. The cause was found (the waves' "
        "pressure did not fade with depth) and fixed; the drift halved, but is not right yet:</p>" + drift
        + "<p>This stays an open point for the build task (piece D3). Also open: shapes are boxes; a vessel is not "
          "pushed back by what she hits.</p>"
        + "<p class='d'>" + MACHINE + "</p>")


def shore():
    brk = table(["Sea", "Surf zone (bay / beach / headland)", "Breakers", "Run-up above still water",
                 "Water runs up the beach"], [
        ["North Sea", "128 / 68 / 40 m", "1.8–2.4 m in 2.3–3.0 m of water", "0.5–0.9 m", "33 / 18 / 12 m"],
        ["Atlantic swell", "180 / 124 / 72 m", "3.3–4.0 m in 4.1–5.1 m", "1.1–2.1 m", "74 / 41 / 27 m"],
        ["Tropical", "120 / 56 / 28 m", "1.4–1.8 m in 1.8–2.2 m", "0.3–0.6 m", "20 / 11 / 7 m"]])
    return (
        "<h2 id='shore'>6. Waves that break on a shore – on 0571's terrain</h2>"
        "<p>0312 could only do a straight beach. Now tried: an invented coast of 1 × 1 km (a bay with a sandbar, a "
        "plain beach, a headland, an island) as a depth map – what 0571's terrain will give – and <b>wave rays</b> "
        "over it. The waves bend into the bay and round the headland, grow, break, run up the sand and leave it wet. "
        "11 tests pass.</p>"
        + pics(fig("img/rays.png", "One swell over the invented coast: rays (orange) and crest lines (white) bend "
                   "towards the shallow water.", "h"),
               fig("img/surface_t.png", "North Sea type on that coast, one moment from above: breaking on the sandbar "
                   "and the beach, wet sand darker. A drawing from the numbers – not a render yet.", "h"))
        + pics(video("img/shore.mp4", "The same from above, moving (a drawing from the numbers).", "h"))
        + brk
        + pics(fig("img/runup.png", "A cut across the bay: where the waves start to break and how far the water runs "
                   "up.", "w"))
        + ul([
            "Rays beat the other way tried (a front marched over the grid): they match the straight-beach tables "
            "within 0.24 % and are 3–4 × faster.",
            "Only waves of 20 m and longer need a map (35–45 of the 64). 8 groups of waves look right for most seas, "
            "15–16 for the North Sea. Size in the cache folder: 5 MB per km². Making them: 5–11 s for a coast, in the "
            "background.",
            "<b>What 0571 must give</b> (note for its briefs, under \"For the lead\"): the terrain's height as numbers "
            "at 2 m or finer near the shore, the sea's own still-water level, the shore band, one \"wetness\" input "
            "on the ground's material, a stamp when a tile's height changes.",
            "<b>Found:</b> 0405's fine sea reaches 60 m round the camera; a surf zone is 100–180 m wide. A beach shot "
            "needs a fine patch the size of the band.",
            "<b>Open:</b> waves do not bend round the back of an island yet (no diffraction), no Cycles picture of "
            "the surf yet (the cost in Blender is an expectation), the foam of 0404 must fade out in the surf."])
        + "<p class='d'>" + MACHINE + "</p>")


def presets():
    return (
        "<h2 id='presets'>8. Vessel kinds (presets)</h2>"
        + ul([
            "0312's nine kinds (RIB, CTV, tug, multicat, PSV, cable-layer, barge, jack-up, yacht) float as before. "
            "<b>Three faults in their numbers</b>: the roll time puts the centre of gravity above the deck for 6 of 9 "
            "(store the stability instead – \"GM\"); the barge's tonnes and draught disagree; the yacht's draught "
            "includes her keel.",
            "Where they live: Settings &gt; Locations gets a kind <b>\"Vessels\"</b> (the 14th), like Sea presets – "
            "Company / Department / Mine, one small file per vessel kind.",
            "Units: knots, tonnes, tonnes-force, °/s are there (0531). Missing: kW, seconds for a period, °/min and "
            "\"vessel lengths\" – four small additions.",
            "The public ship (the demo's bare ship with her deck crane) is a good test hull: 120 × 27 m, 16,700 t, "
            "found afloat within 2 cm of her design waterline."]))
