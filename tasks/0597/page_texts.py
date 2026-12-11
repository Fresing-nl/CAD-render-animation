"""Task 0597: the pick page's texts that follow the final pictures, the checker's findings and the choices."""

SEARCH = ("Study 0597, vessels on the sea round 2 for Fresing Render: the ship wake round 2 (slick, turquoise trail "
          "that fades over minutes along the real path, fast-boat wake, propeller churn) today vs new, vessels that "
          "travel through the waves, driving and paths with the vehicles' drive tool, floating things that get hit, "
          "waves breaking on a shore, the camera under water, vessel presets, build tasks and the owner's choices.")

SHORT = [
    "<b>The wake round 2 works</b> – the slick, a turquoise trail that fades over minutes and lies where the ship "
    "really sailed (round a turn, up to a stop), propeller churn, a narrow wake for fast boats. It renders as fast as "
    "today's wake. Pictures in section 1.",
    "<b>0312 on today's sea:</b> its numbers still hold where the sea did not matter (vessel kinds, the driving "
    "model). What changed: the sea is drawn with pushed crests and a current, so everything that reads the water "
    "(floaters, the shore, a bow pushed on at a turbine) reads it <b>as drawn</b> now.",
    "<b>Vessels that travel</b> are moved by the waves they meet (faster into the waves, slower with them) – on "
    "0403's design, keys at Build, about 650 keys a minute per vessel, no cost while playing beyond today's.",
    "<b>Driving:</b> the vessel sits behind the vehicles' drive tool (0598) – one tool, no second recorder. 16 "
    "points where that tool does not fit a vessel yet are written down for the lead to merge into 0598's note.",
    "<b>Floaters</b> are solved together now: 0.6 ms each per frame (0312: 1.2). The container's ±29° roll is "
    "explained and calibrated down to ±11°. They still drift too fast on waves alone – open.",
    "<b>Breaking waves</b> now follow a curved coast (0312: straight beaches only) on the kind of terrain 0571 "
    "will make. They wait for 0571's terrain.",
    "<b>Under water</b> works on today's sea with a real water body, at 1.4 to 1.9 × today's render time.",
    "<b>Build tasks:</b> 7 groups, 21 pieces, cut so that each group's pieces can run side by side. My advice: the "
    "wake first (right after 0403), then travelling vessels, driving, floaters; under water any time; the shore "
    "after 0571.",
]

WAKE_TEXT = {
    "top_turn": "from a drone, 400 m up: 10 kn straight, a quarter turn to port (radius 300 m), 200 m further on. "
                "North Sea, clear day. Today's wake is a short straight band behind the ship wherever she came "
                "from; round 2 lies on the curve she sailed.",
    "aft_day": "looking aft from 120 m up, after 10 minutes straight at 10 kn. North Sea, clear day.",
    "stern_close": "close over the stern at 10 kn: the propellers' churn. North Sea, clear day, Medium sea detail.",
    "aft_overcast": "the same view as above under a closed sky.",
    "fast_day": "an invented 9 m RIB at 20 kn (the app's limit today) on a sheltered fjord, both sides. Today: the "
                "ship's wide wedge with stripes and a white sheet round the boat. Round 2: a narrow V (10°), the "
                "hollow behind the transom, a turquoise stripe.",
    "dp_current": "holding her place for 10 minutes, bow into a 0.5 m/s current (no thrusters pushing sideways). "
                  "Today: a patch that is gone within half a ship's length. Round 2: the propellers' wash drifts "
                  "away with the current, about 300 m.",
    "clip": "Round 2 only – today's app cannot turn a vessel. 7 minutes in 13 seconds (36 × faster): 10 kn, a "
            "quarter turn, slowing down, lying still for 2 minutes. The trail stays where she sailed and fades. "
            "(The white caps jump because a frame is 3 s of sea.)",
    "weak": [
        "<b>Fine parallel lines in the water close to a low camera</b> (the stern picture, bottom right of the "
        "holding picture, both sides): that is <b>today's sea</b>, not the wake – the same with 24 and 96 samples "
        "and with Low and Medium detail. Most likely the sea mesh's own lines; not looked into further. A fault "
        "for the Sea lane.",
        "The fast boat sits too high on her outboards' legs (lift, trim and the hollow were set by eye) and has "
        "<b>no spray</b>; the rooster tail is weak.",
        "Close behind the stern the two propeller streams run into one white-and-turquoise field; they read as two "
        "only at low power (the holding picture).",
        "Holding her place: the trail is straight as a ruler and probably stronger than a real wash – its strength "
        "follows the speed through the water, not the propellers' load. Thrusters pushing <b>sideways</b> are not "
        "done.",
        "Towards the horizon the slick is a lighter band, not a mirror.",
        "The picture from the drone has a strip of hazy sky along its top edge (the camera, not the wake).",
        "A track that crosses itself keeps its first and last passage; a third one in between is lost. High sea "
        "detail was not tried with round 2.",
    ],
}

UNDER_TEXT = {
    "split": "Half in, half out of the water (clarity 20 m) – nothing is made per frame. Today's app shows a black "
             "band where the surface is.",
    "cost": [
        ["The water body (with the surface seen from below)", "× 1.4 (small trial) to × 1.7 (the pictures above)",
         "always on when the camera is under water"],
        ["Lighter looking up, darker looking down", "+29 %", "on"],
        ["Light dancing on the seabed and hull", "+7 %", "on"],
        ["Drifting specks", "about nothing", "on"],
        ["Light shafts", "+110–120 %", "a tick, off by default (choice 7)"],
    ],
    "notes": [
        "It switches on by itself when the camera is below the surface; above water nothing changes, except that "
        "parts under the surface get dimmer light. Only choices are saved (Clarity – it exists –, Lens dome, Light "
        "shafts, Specks).",
        "Clarity 4 m shows almost nothing at the hull: the thrusters are 6–8 m away and by the app's own meaning of "
        "clarity 1–2 % of them is left. The words beside Clarity should say what one sees at which distance.",
        "0312's bright spot opposite the sun: the lens dome reflected the sun behind the camera. This way needs no "
        "dome surface at all (or one without reflection for the split view).",
        "<b>Not good yet:</b> the hull-foam sheet shows from below as a pale flat patch (first frames of the clip); "
        "in the split view the far sea above water looks pale and flat; slight blotches in the haze at 100 % (16 "
        "samples); the test hull is a plain box.",
        "Render times of these pictures (1 core, 16 samples, 1920 × 1080): today 343 s, with water 638 s; the clip "
        "33 s a frame at 480 × 270.",
    ],
}

CHECK = (
    "<p>A helper that wrote none of the code got the job of breaking four prototypes (floaters, travelling vessels, "
    "shore, driving). It ran its own cases, on its own waves and beaches.</p>"
    "<div class='tbl'><table><thead><tr><th>Confirmed</th><th>Found wrong</th><th>What was done</th></tr></thead><tbody>"
    "<tr><td>Same input gives the same result, bit for bit (floaters, driving). One floater alone moves exactly as "
    "among 99 others. Hits keep the momentum. Things float at the right depth.</td>"
    "<td>Floaters drifted far too fast on waves alone (330 m in 10 minutes), in a direction that changed with the "
    "random sea.</td><td>Cause found and fixed in part: drift halved, still open (section 5).</td></tr>"
    "<tr><td>The container's roll on another random sea, twice as long: the same within 1°.</td>"
    "<td>The fast way of reading the water was less exact than stated.</td><td>Fixed: 0.1 mm on average.</td></tr>"
    "<tr><td>Waves met while sailing: the periods and their direction (shorter into the waves), the same at 24, 30 "
    "and 60 frames a second, the thinned keys within 1 mm / 0.01°.</td>"
    "<td>The vessel's motion crashes on a flat sea or a one-frame clip, and a clip that starts inside a turn is up "
    "to 2° off.</td><td>Listed as tests for the build task (B1).</td></tr>"
    "<tr><td>Shore: waves bend and grow as theory says on three beaches of its own; the run-up formula.</td>"
    "<td>Waves running along the shore or coming from the land got an empty map.</td>"
    "<td>Listed as tests for the build task (E1).</td></tr>"
    "<tr><td>Driving: turning circle and crash-stop distance of all nine kinds.</td>"
    "<td>Seven faults: letting go of the lever stopped a ship faster than full astern, a RIB made 55 kn astern, hold "
    "lost a current, Space ran 18–45 % too far, speed wrong in a cross current, a doubled path point crashed, no "
    "limits on the controls.</td><td>All seven fixed, 19 → 51 tests.</td></tr>"
    "</tbody></table></div>"
    "<p class='d'>The wake and the under-water pictures were not part of this check. The wake has 13 tests of its "
    "own, among them renders that prove the material computes what the formulas say. Full list: "
    "<code>tasks/0597/check/FINDINGS.md</code>.</p>")

# (key, title, why, [(value, label, star)])
QUESTIONS = [
    ("first", "1. What is built first after 0403?",
     "0403 (the ship moves with the real sea) is next in the Sea lane. After it:",
     [("wake", "The wake round 2 (group A) – the part you asked for by name; shows in every vessel shot", True),
      ("travel", "Travelling vessels first (group B), the wake after", False),
      ("under", "Under water first (group F) – small and stands alone", False)]),
    ("moves", "2. Does the vessel really move?",
     "Today the vessel stands still and the water moves past (\"Ahead 10 kn\"). A trail that lies where she sailed, "
     "several vessels and driving all need a vessel that moves through the scene; the camera then follows her or "
     "watches her pass.",
     [("both", "She really moves along a line; \"Ahead 10 kn\" stays as the quick way for a standing shot", True),
      ("moves", "She always moves – \"Ahead\" goes away", False),
      ("stands", "Keep it as today; only the trail is drawn as if she had sailed", False)]),
    ("trail", "3. How long does the trail stay?",
     "At sea the bubbles of a ship were measured 10–30 minutes behind her. From the air the eye loses the trail "
     "sooner. One slider \"Trail\" scales it in any case; this is its middle.",
     [("tuned", "As in the pictures: white ½ minute, turquoise 1–3 minutes, calm slick about 10 minutes", True),
      ("short", "Half as long – tidier in wide shots", False),
      ("long", "Twice as long – nearer to the measurements", False)]),
    ("far", "4. A vessel far from the camera in a heavy sea",
     "The fine sea is drawn round the camera. Far away the water is flatter than the waves that move the vessel, so "
     "hull and water do not match by some pixels (table in section 3).",
     [("drawn", "Draw the waves out to the farthest vessel; beyond that she moves only on the waves drawn under "
                "her – never a gap, a little calmer far away", True),
      ("full", "Always her full motion – a gap of some pixels in a storm far away", False)]),
    ("roll", "5. How much does a floating container roll?",
     "On a Bft 4 sea, 2σ (it is past this 5 % of the time). Real boxes roll a lot; too much looks wrong.",
     [("11", "±11° – the calibrated damping", True),
      ("9", "±9° – calmer", False),
      ("20", "±20° – as 0312 had it", False)]),
    ("shore", "6. Breaking waves on a shore – when?",
     "They need a terrain with depth. 0571 (surroundings maker round 2) will make it; your picks for 0571 are not "
     "pasted yet.",
     [("wait", "After 0571's terrain and shore band – one way of making a coast", True),
      ("beach", "Sooner, on one built-in beach background (a fixed invented coast), the free terrain later", False)]),
    ("shafts", "7. Under water: light shafts",
     "Shafts of light towards the sun look good but double the render time (+110–120 %). The dancing light on the "
     "seabed costs 7 %.",
     [("off", "Off by default; a tick \"Light shafts (slow)\"", True),
      ("on", "On by default", False)]),
    ("kinds", "8. Which vessel kinds come first?",
     "Each kind = a preset: size, tonnes, speed, turning circle, stopping distance, thrusters, roll time.",
     [("all", "All nine: RIB, CTV, tug, multicat, PSV, cable-layer, barge, jack-up, yacht", True),
      ("three", "Three first: CTV, tug, PSV – the others later", False)]),
]

LEAD = [
    "<b>0598 (drive / path tool):</b> <code>tasks/0597/r1/FOR-0598.md</code> is on <code>main</code> since 10 Dec "
    "~20:00 (point 16 added later that evening) – 16 points where DRIVE-API v1 does not fit a vessel yet: the reference point (pivot, 3/8 L from the "
    "bow) and where <code>v</code> is defined; heading keys of a piloted kind are commands; the current in "
    "<code>plan</code> <b>and</b> the live drive, and in the pilot's target; wind in <code>Surface</code>; speeds "
    "through the water and over the ground in the Track; controls logged as applied (Space = full astern); metres "
    "left to a piece's end; presses since the last tick; \"n × 11\" lists 12 columns; a hold flag and arrive-at "
    "times; a \"push\" piece; <code>follows=\"towed\"</code> and <code>Piece.from_track</code>; axes → thrusters "
    "need an allocation into <code>vessel_work.Command</code>; one C2 curve is fine for vessels; the shared "
    "core must drop doubled path points and refuse a NaN point. No second recorder was built. <b>0598 finished (DRIVE-API v2) without these points</b> – its note says they are merged from here: they belong in the note as "
    "v3 before the brief of its V0 (drive core). v2's own changes (C2 curve, helper points, speed keys at a steady "
    "rate) fit the vessel as built.",
    "<b>0571 (terrain, O1 / O5):</b> <code>tasks/0597/shore/INTERFACE-0571.md</code> – heights as numbers on tiles "
    "of ≤ 2 m near the shore; the sea's own still level (<code>fr_waterline_z</code>), not a second one; O5 hands "
    "over the shore band, its offshore edge and the beach slope; the Sea lane draws the water in the band; one "
    "\"wetness\" input on the ground's material; a change stamp per tile.",
    "<b>0403:</b> nothing in its brief has to change. Group B builds on its <code>raw_rows</code>, "
    "<code>oscillator</code>, <code>SPEC_GAINS</code>, <code>ROLL_GROWTH</code> as they are on "
    "<code>prep/0403-sea-s3</code>; keep them functions of plain rows. Two wishes: the roll damping taken from "
    "<b>the sea</b> (not from the run – up to 23 % off on 300 s runs), and the wake's band of its piece D will be "
    "replaced by A2 – keep D small.",
    "<b>0578:</b> its foam outline is measured once at rest and follows the one vessel rig. A travelling vessel "
    "needs it tied to her own place and heading (piece B4).",
    "<b>0405:</b> the sea's <code>near</code> should come from the farthest floating model, not one model's size "
    "(B4); a surf zone (100–180 m) is wider than the 60 m fine ring (E2).",
    "<b>Faults in today's app found on the way</b> (no task yet): \"Ahead\" stops at 20 kn; the hull-foam belt "
    "grows 0.35 m per knot whatever the boat's size (a white sheet 8–10 m wide round a 9 m RIB); \"Bow: from the "
    "hull\" read the RIB's bow at the wrong end (outboards make the stern's waterline narrow); the Kelvin wedge is "
    "19.5° for every boat.",
    "<b>Saved data:</b> new choices only – the list of vessels (model, kind, size, roll time, its line), a "
    "floater's mark and weight, the under-water ticks, the trail slider. Passage maps, shore maps, keys of vessels "
    "and floaters are derived: cache folder or rebuilt at Build, no upgrade step. Round 2 <b>replaces</b> today's "
    "wake look – fine before the baseline; after it this needs the \"never changes its look by itself\" rule.",
    "<b>Step kinds:</b> the drive step (C2) and a possible \"Sail a line\" step wait for 0585g's registry.",
    "<b>Prototypes:</b> all in <code>tasks/0597/</code> (wake, travel, r1, floaters, shore, under, check) – no app "
    "file was changed, nothing is on a code branch. Copied from 0312's branch: its <code>vessels_proto</code>, "
    "<code>floaters.py</code>, <code>shore.py</code> (named in each folder's README). 0403's prototype "
    "<code>vessel_motion.py</code> is copied as <code>travel/vm0403.py</code> (one import line changed).",
    "<b>Not done / open:</b> DP wash with thrusters pushing sideways; spray of a fast boat; the surf in a Cycles "
    "picture; diffraction behind an island; wave drift of floaters (container still 2 × too fast, pallet too slow); roll damping growing with "
    "speed; High sea detail with the round 2 wake.",
]
