"""Task 0597: the build tasks, the owner's choices and the lead's list – one place for the pick page and the report.

Cut by study 0585's rule: per group an API / core piece first (the worker itself), then pieces side by side, one owner
per file. Sizes: S = up to a day's session, M = one long session with helpers, L = more than one session."""

from page_frame import question, table, tick, ul

# (letter, star, title, what the owner gets, waits for)
GROUPS = [
    ("A", True, "The wake round 2",
     "The slick, the turquoise trail that fades over minutes and lies where the vessel sailed, propeller churn, "
     "the narrow fast-boat wake. Five pieces; first in the Sea lane after 0403.", "0403 (and 0578)"),
    ("B", True, "Vessels that really travel",
     "A vessel sails a line through the sea, moved by the waves she meets; several vessels in one scene; foam and "
     "wake per vessel; nine vessel kinds as presets in Locations.", "0403; its wake pieces want A"),
    ("C", True, "Drive a vessel yourself, or draw her path",
     "The shared drive / path tool with a vessel behind it: lever, helm, sideways, spin, Space = stop and hold; "
     "crabbing in a current; ready manoeuvres (come alongside, push on at a turbine).",
     "B, 0598's drive core, the step kinds registry 0585g"),
    ("D", True, "Anything floats and can be hit",
     "Containers, pallets, buoys, a person in a life jacket: float, drift, get hit by a vessel and by each other, "
     "rocked by a passing vessel's waves. Keyed at Build.", "0403; hits by a moving vessel want B"),
    ("E", False, "Waves that break on a shore",
     "On 0571's terrain: waves bend round the coast, break, run up the beach, wet sand. Needs 0571's terrain (O1) "
     "and shore band (O5) first.", "0571 O1 + O5; the fine sea reaching the surf zone"),
    ("F", True, "The camera under water",
     "Looking up at a hull, down a monopile, half in / half out of the water – on today's sea. Stands alone: can go "
     "any time the Sea lane is free.", "nothing (0403 not needed)"),
    ("G", False, "Wake, vessels and floaters on the 3D page",
     "With 0407 (the 3D page draws the same sea): the trail as one small texture, the vessels' and floaters' keys.",
     "0407, A and B"),
]

# (id, group, title, owns, model · effort, size, waits for)
PIECES = [
    ("A1", "A", "Wake core (API first): the track through the water, the passage map, the fields as formulas",
     "new <code>core/wake.py</code> + tests; map files in the cache folder", "Opus · High", "M", "0403"),
    ("A2", "A", "The water's material reads the map: foam, turquoise, slick, Kelvin waves along the curve",
     "new <code>blender/wake.py</code>; one hook in <code>surroundings.py</code> (the worker)", "Opus · High", "M", "A1"),
    ("A3", "A", "Propeller churn, thruster wash on DP, the wake in a current",
     "<code>core/vessel_work.py</code>, <code>blender/vessel_work.py</code> (after 0403's piece D)", "Opus · Medium", "S", "A1"),
    ("A4", "A", "The fast-boat wake: narrow V by speed and length, trough, rooster tail, trim",
     "new <code>core/wake_fast.py</code>, <code>blender/wake_fast.py</code>", "Opus · High", "M", "A1"),
    ("A5", "A", "Panel rows, guide, pictures, PC check, tour stop, function entries",
     "<code>ui_vessel_motion.py</code> (Vessel at work rows), guide, tour, PC check (the worker)", "Sonnet · Medium", "S", "A2–A4"),
    ("B1", "B", "Vessel list + track (API first): several vessels per scene, each with its line; motion from the "
     "waves she meets", "<code>core/vessel_motion.py</code> (on 0403's), new <code>core/vessel_track.py</code>, "
     "<code>props.py</code> (adds), <code>fields.json</code>", "Opus · High", "M", "0403"),
    ("B2", "B", "Keyed rig per vessel, Still / Level parts, the far-vessel rule",
     "<code>blender/vessel_motion.py</code>, <code>ops_vessel_motion.py</code>", "Opus · High", "M", "B1"),
    ("B3", "B", "Vessel kinds: nine presets, Locations kind \"Vessels\", four units, hull reader (signed rays)",
     "new <code>core/vessel_kinds.py</code>, <code>core/locations.py</code> (one line), <code>core/units.py</code>",
     "Opus · Medium", "S", "B1"),
    ("B4", "B", "Foam outline and wake per travelling vessel; the sea drawn out to the farthest vessel",
     "<code>surroundings.py</code> (0578's outline per vessel), <code>blender/wake.py</code>", "Opus · Medium", "S", "B2, A2, 0578"),
    ("B5", "B", "Panel (list of vessels), guide, PC check incl. a Heavy line (3 vessels on the stress model), tour",
     "<code>ui_vessel_motion.py</code>, guide, tour, PC check (the worker)", "Sonnet · Medium", "S", "B2–B4"),
    ("C1", "C", "The vessel's model behind the drive tool: lever, helm, thrusters, stop and hold, pilot, current",
     "new <code>core/drive_vessel.py</code> + tests (prototype: <code>tasks/0597/r1/</code>)", "Opus · High", "M", "0598's drive core"),
    ("C2", "C", "The Sea lane's bake hook: a driven or drawn line → the vessel's keys, thrusters and wake",
     "new <code>blender/drive_sea.py</code> (registers in the drive tool's bake hooks)", "Opus · Medium", "S", "C1, B2, 0585g"),
    ("C3", "C", "Ready manoeuvres: come alongside, push on at a turbine, turn on the spot, tow a barge",
     "new <code>core/manoeuvres.py</code>", "Opus · Medium", "S", "C1"),
    ("D1", "D", "Floaters core (API first): the batched solver, water as drawn, drift, calibrated roll damping",
     "new <code>core/floaters.py</code> + tests (prototype: <code>tasks/0597/floaters/</code>)", "Opus · High", "M", "0403"),
    ("D2", "D", "Floaters in the app: mark a part or prop as floating, Build keys them, thinned",
     "new <code>blender/floaters.py</code>, <code>ops_floaters.py</code>, <code>ui_floaters.py</code>", "Opus · Medium", "M", "D1"),
    ("D3", "D", "Hits: vessel ↔ floater ↔ floater, a passing vessel's waves, wave drift calibrated",
     "new <code>core/floater_hits.py</code>", "Opus · High", "S", "D1; B1 for moving vessels"),
    ("E1", "E", "Shore core (API first): wave rays over the terrain's depth, the maps, breaking and run-up",
     "new <code>core/shore.py</code> + tests (prototype: <code>tasks/0597/shore/</code>)", "Opus · High", "M", "0571 O1"),
    ("E2", "E", "The sea in the shore band: waves from the maps, white water, the fine sea sized to the surf zone",
     "new <code>blender/shore.py</code>, one hook in <code>surroundings.py</code>", "Opus · High", "L", "E1, 0571 O5"),
    ("E3", "E", "Wet sand and run-up on the terrain's material; maps re-made when the terrain changes",
     "the terrain's material socket (0571), <code>blender/shore.py</code>", "Opus · Medium", "S", "E2"),
    ("F1", "F", "Under water: the water body, light from above, the hull and piles from below, the half-in view",
     "new <code>blender/underwater.py</code>, one hook in <code>world.py</code> / <code>surroundings.py</code>",
     "Opus · Medium", "M", "–"),
    ("G1", "G", "The 3D page: the wake's map as one texture and its formulas, vessels' and floaters' keys",
     "<code>blender/web3d*.py</code>, <code>fr_page.js</code> (Web 3D lane, with 0407)", "Opus · Medium", "M", "0407, A2, B2"),
]

COVERED_BY_0403 = [
    "the standing vessel's motion on the ocean type's 64 waves (one set of hull numbers, roll damping that grows)",
    "the vessel's heading = \"Waves from\"",
    "the wake's band drifting with a current (today's straight band) and the jets sheared by it",
    "sea cables leaning in a current",
]


def ticks():
    out = ["<h2 id='tasks'>10. Build tasks – tick what you want built</h2>"
           "<p>Order in the Sea lane today: <b>0578</b> (hull foam per floating model, running) → <b>0403</b> (the "
           "vessel moves with the real sea – brief next) → the groups below. 0406 (one bigger wave) and 0407 (the 3D "
           "page's sea) stay reserved. Each group starts with a core piece; the rest of its pieces can then run side "
           "by side.</p>"]
    for letter, star, title, text, waits in GROUPS:
        out.append(tick(letter, title, text + " <i>Waits for: %s.</i>" % waits, star))
    out.append("<h3>The pieces</h3>")
    out.append(table(["Piece", "What", "Files it owns", "Model · effort", "Size", "Waits for"],
                     [[p[0], p[2], p[3], p[4], p[5], p[6]] for p in PIECES]))
    out.append("<p class='d'>Size: S = a short session, M = one long session with helpers, L = more than one "
               "session. Shared files (<code>props.py</code>, <code>surroundings.py</code>, the tour, the PC check, "
               "the guide) stay with each task's own worker.</p>")
    out.append("<h3>Already covered by 0403 (not built twice)</h3>" + ul(COVERED_BY_0403))
    return "".join(out)


def markdown_table():
    """The same pieces for the task file's report."""
    lines = ["| Piece | What | Owns | Model · effort | Size | Waits for |", "| --- | --- | --- | --- | --- | --- |"]
    for p in PIECES:
        owns = p[3].replace("<code>", "`").replace("</code>", "`")
        lines.append("| %s | %s | %s | %s | %s | %s |" % (p[0], p[2], owns, p[4], p[5], p[6]))
    return "\n".join(lines)
