"""Task 0646: the words of the pick page (make_page.py calls build with its helpers)."""

from __future__ import annotations

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def md(s):
    """The little markdown FINDINGS.md uses: links, bold, code."""
    from page_frame import esc
    s = esc(s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def findings_rows():
    rows = []
    for line in open(os.path.join(HERE, "FINDINGS.md")):
        if re.match(r"\| \d+ \|", line):
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            rows.append([md(c) for c in cells])
    return rows


def build(g):
    pair, one, clip, card, table, ul, question, tick, pics, res, secs, ratio, R = (
        g["pair"], g["one"], g["clip"], g["card"], g["table"], g["ul"], g["question"], g["tick"], g["pics"],
        g["res"], g["secs"], g["ratio"], g["R"])
    S = []
    a = S.append

    def n(name, sub=""):
        t = secs(name, sub)
        return "%d s" % round(t) if t else "–"

    tm = g["tm"]

    def timing_table(cases, base, base_motion=None):
        b0 = tm(base)
        rows = []
        for name, what in cases:
            d = tm(name)
            ref = tm(base_motion) if (base_motion and name.endswith("_m")) else b0
            if d is None:
                rows.append([what, "–", "–", "–", "–"])
                continue
            rows.append([what, "%.1f s ± %.1f" % (d["s"], d["spread"] / 2),
                         ("× %.2f" % (d["s"] / ref["s"])) if ref else "–", "%.1f s" % d["proto_s"], "%d MB" % d["peak_mb"]])
        return table(["Case", "Render (mean of 2)", "× today", "Set-up", "Peak memory"], rows)

    def pb(scene, protos):
        d = R.get("playback:%s:%s" % (scene, protos), {})
        return ("%.0f ms" % d["frame_ms_median"]) if d else "–"

    a("<h1>0646 – The water at the edge: where the sea meets a wall, a hull, a pile or a shore</h1>")
    a('<p class="d">Study, 10 Dec 2026 · findings and prototypes, nothing in the app changed · every picture rendered '
      "with the app's own sea (<code>core/sea.Spec</code>) and a prototype script that patches it at run time "
      "(<code>tasks/0646/proto.py</code>) · <b>web machine: 4 cores, no graphics card, Cycles on the processor</b> – "
      "the times only compare one picture with another; your RTX 3090 will be many times faster · invented models only "
      "(the app's test crane, the app's Quay and Vessel deck backgrounds, a monopile with a transition piece and a "
      "beach made of plain shapes) · the commercial water add-on you showed was not opened, read or used – only its "
      "public product pictures were looked at, to see what users expect.</p>")

    a(card("<b>In short</b>" + ul([
        "<b>Today every edge is a plain cut.</b> The quay wall, the hull, the pile and the beach end where the water "
        "plane cuts them: no wet band, no foam line, no water climbing the wall. The beach is the worst: the opaque sea "
        "runs into the sand at full wave height. From above, 3–10 m of clear tropical water shows nothing of the "
        "bottom – the water is opaque.",
        "<b>The waterline on a structure</b> (★ recommended): a wet band that rises and falls with the drawn waves at "
        "that very spot (the Spec's own rows, the same clock) with drips, and a thin lace of foam only where a part goes "
        "<i>down through</i> the water – a pile, a quay wall, a hull. A machine standing on the water plane gets none "
        "(0570's \"snow round the foot\" is gone).",
        "<b>Reflected waves at a wall</b> (★): a mirrored copy of the Spec's rows in front of the quay wall "
        "(R = 0.9, fading over 1.5 wavelengths) – the cross-hatched chop of a real quay, still one sea.",
        "<b>A shore</b>: see-through water by depth, waves that shorten their height to 0.78 × depth, a run-up edge "
        "that moves with the long waves (Stockdon 2006), wet sand behind it, a glossy sheet and a foam lace. It "
        "belongs to 0597's shore pieces (E) and waits for 0571's terrain; breaking waves need more (section 4).",
        "<b>Light in shallow water</b> (★ the pattern from the Spec): a light net worked out from the same waves, "
        "laid on the bottom through the water's shadow rays – it survives animation frames (where the app switches "
        "caustics off) and costs little. Cycles' own caustics and the shadow caustics (MNEE) were tried too: see "
        "section 5.",
        "<b>Under water</b>: the shallow-water pieces make the view from below right too (the bottom seen through, "
        "the light net, the surface as a mirror outside the window); the water body itself is 0597's piece F1.",
        "<b>Cost</b> (web machine, section 9): the waterline pieces in their light form (16 of the sea's rows in the "
        "band and in the reflection's shading) cost 1.19–1.24 × on the quay and 1.04–1.07 × on a hull or a pile – inside "
        "1.3 ×. <b>See-through shallow water is not</b>: 1.7–2.3 × where the water is clear and shallow (the bottom is "
        "now rendered at all), nothing where the sea is deep. That needs your yes (question in section 5). The light "
        "pattern itself adds 1.12–1.20 × on top of see-through water; Cycles' caustics add 1.35 ×, MNEE 2.0 ×.",
    ])))

    # ---- 1 today's edges ----------------------------------------------------------------------------------------
    a("<h2>1 · Today's edges, judged</h2>")
    a("<p>Each picture is today's app (0.2.4xx on <code>main</code>, 10 Dec), 1920 × 1080, 24 samples, frame 36 "
      "(1.5 s in), the app's still settings (caustics on). Click any picture to see it full size; click again for "
      "100 %.</p>")
    a(pics(one("quay_calm_before", "Quay, Harbour (calm)"), one("quay_bft5_before", "Quay, North Sea (Bft 5)"),
           one("quay_wall_before", "Quay wall, close"), one("hull_before", "Vessel deck: the hull"),
           one("hull_close_before", "The hull, close"), one("pile_before", "Monopile + transition piece"),
           one("pile_close_before", "The transition piece, close"),
           one("foot_before", "The test crane standing on the water plane (frame 1)"),
           one("shore_before", "A 1:12 beach (plain shapes)"), one("swash_before", "The beach's edge, close"),
           one("above_before", "3–10 m of clear water from above (Tropical)"),
           one("under_before", "Under water, looking up at the surface")))
    a(table(["Picture", "What reads as fake", "Fix (section)", "Cost of the fix"], [
        ["Quay, calm and Bft 5", "The wall ends in a knife-sharp line at the water; no darker wet band, no film "
         "running down; the water in front moves exactly like the open sea – no chop from waves bouncing back.",
         "Wet band + edge foam (2), reflected waves (3)", "see 9"],
        ["The hull", "Today's hull-foam strip lies on the water as a flat grey-white sheet with a hard outer edge – it "
         "reads as a plastic skirt or ice. Under it the hull meets the water in a plain cut.",
         "Wet band + a thin foam lace at the hull (2); the strip's own look stays 0578's", "see 9"],
        ["Monopile / transition piece", "A plain cut; nothing climbs the pile, no foam line round it. (0578 rightly "
         "gives fixed piles no ring – the lace here is much thinner and sits on the pile.)",
         "Wet band + edge foam (2)", "see 9"],
        ["Crane on the water plane", "A white foam patch round the machine's foot – 0570's fault, \"reads as snow\" "
         "(today's hull foam measures every part within 0.6 m of the water).",
         "Foam only where a part goes down through the water (2) – none here", "0"],
        ["Beach", "The sea stays deep-water blue and opaque up to the sand and runs up it at full wave height – from "
         "close by a 1–2 m blue wall of water standing on the beach; no surf, no wet sand, no run-up.",
         "The shore prototype (4)", "see 9"],
        ["Clear water from above", "Nothing of the bottom shows through 3–10 m of Tropical water: the water's "
         "surface is opaque, the seabed is only seen with the cut-away.", "See-through by depth + the light net (5)",
         "see 5"],
        ["Under water", "From below the surface is a black ceiling (the sea is opaque and unlit from below); the sand "
         "is lit as if there were no water at all – no haze, no colour, no light net.",
         "Under water (6) with 0597's F1", "see 6"],
    ]))

    # ---- 2 the waterline on a structure ---------------------------------------------------------------------------
    a("<h2>2 · The waterline on a structure: a wet band and foam where it meets the water</h2>")
    a(card("<b>How it is made</b> (prototype <code>proto.wet</code>, <code>proto.foam</code>)" + ul([
        "<b>Wet band.</b> In the material of every part that goes down through the water, the height of the drawn sea "
        "is worked out <i>at that point of the part</i>: the sum of the Spec's rows that the sea's geometry draws "
        "(waves of 1 m and longer), with the same clock driver the sea has (a simple expression – scripts may be "
        "off). Up to ~0.05–0.65 m above that line the part gets a fresh film (darker, glossy, a clear coat), with "
        "vertical drips from a stretched noise; above it a lighter dark band up to the reach of the highest recent "
        "water (0.75 × Hs, twice at a reflecting wall). It moves with every wave, also in animation frames.",
        "<b>Edge foam.</b> A Geometry Nodes step on the sea stores each sea point's distance to the parts that go "
        "<b>down through</b> the water: lowest point deeper than the deepest trough (still level − 0.75 Hs − 0.5 m) "
        "and reaching above the still level. The water's material mixes in a lace (moving 4D noise) within 1.4 m of "
        "them, its strength by the sea state (a whisper in a calm harbour, more at Bft 5–7). A machine that stands "
        "on the water plane is not such a part – it gets no foam.",
        "<b>Compared:</b> foam from an occlusion test looking down from the water (AO, a shader-only trick): it also "
        "finds the pile and leaves the crane alone, but it cannot tell a pile from a shallow seabed – over a beach or a "
        "dock floor the whole shallow water would foam – and it adds rays at every point of the water.",
    ])))
    a("<h3>Quay, Harbour (calm)</h3>")
    a(pair("quay_calm_before", "quay_calm_after", "today", "wet band + edge foam + reflection"))
    a("<h3>Quay, North Sea (Bft 5)</h3>")
    a(pair("quay_bft5_before", "quay_bft5_after", "today", "wet band + edge foam + reflection"))
    a(pics(one("quay_bft5_after", "all 64 rows in the band and the reflection's shading", "h"),
           one("quay_bft5_lite", "the light version ★: 16 rows in each (the cost under 1.3 ×, section 9)", "h",
               sub="cost")))
    a("<h3>Quay wall, close</h3>")
    a(pair("quay_wall_before", "quay_wall_after", "today", "wet band + edge foam + reflection"))
    a("<h3>The vessel deck's hull</h3>")
    a(pair("hull_before", "hull_after", "today (with today's hull-foam strip)",
           "wet band + edge foam (the strip hidden for the comparison)"))
    a(pair("hull_close_before", "hull_close_after", "today, close", "wet band + edge foam, close"))
    a("<h3>Monopile and transition piece</h3>")
    a(pair("pile_before", "pile_after", "today", "wet band + edge foam"))
    a(pair("pile_close_before", "pile_close_after", "today, close", "wet band + edge foam, close"))
    a("<h3>A machine standing on the water plane (0570's case)</h3>")
    a(pics(one("foot_before", "today: the hull-foam patch round the crane", "t"),
           one("foot_after", "edge foam by the rule: none under the crane, a lace at the pile", "t"),
           one("foot_after_ao", "edge foam by occlusion (AO, looking down): also none here – but any shallow bottom "
               "would foam", "t")))
    a("<h3>In motion</h3>")
    a(clip("quay", "Quay, North Sea: today (left) and wet band + edge foam + reflection (right) – 4 s, 480 × 270 "
           "each, animation-frame settings"))
    a(clip("pile", "Transition piece: today (left) and wet band + edge foam (right)"))
    a(clip("hull", "The hull: today with its strip (left) and wet band + edge foam (right)"))
    a(question("wet", "The wet band on structures", "The band follows the drawn waves at each spot. Option B is "
               "what a texture can do: a fixed band at the still waterline (like the splash zone of the marine looks).",
               [("A", "A – a band that moves with the waves (the sea's own rows, drips, fresh film)", True),
                ("B", "B – a fixed darker band at the still waterline", False),
                ("none", "None – keep today's plain cut", False)]))
    a(question("foam", "Foam where a structure meets the water", "A thin lace on the water round piles, walls and hulls. "
               "Rule A asks the parts (only those going down through the water); B is a shader trick that also foams over "
               "a shallow bottom.",
               [("A", "A – a lace round parts that go down through the water; none under a machine on the water", True),
                ("B", "B – foam from occlusion looking down (no rule; foams over shallow bottoms too)", False),
                ("none", "None", False)]))

    # ---- 3 reflection ------------------------------------------------------------------------------------------
    a("<h2>3 · Reflected waves in front of a wall</h2>")
    a(card(ul([
        "A vertical wall sends the waves back: in front of it the water piles up to about twice the height (a standing "
        "wave, <i>clapotis</i>), and waves that come in at an angle leave at the mirrored angle – a cross-hatched, "
        "choppy patch (sources: section 7, #1).",
        "<b>Prototype</b> (<code>proto.reflect</code>): every row of the Spec that runs towards the wall gets a mirrored "
        "twin (direction turned about the wall, phase chosen so the two meet at the wall), × R = 0.9, fading away from "
        "the wall over 1.5 peak wavelengths (" + str(res("quay_bft5_after").get("reflect_fade_m", "–")) + " m at Bft 5). "
        "The sea's geometry gets the twins of its own rows, the shading all 64. Nothing new is stored: the wall is the "
        "layout's own quay edge.",
        "<b>One sea:</b> the twins are rows of the same Spec with the same ω – what reads the water (the vessel's "
        "motion, cables, floaters near the wall) must read them too: <code>core/sea.Drawn</code> gets the wall "
        "(a build task's job, W2).",
    ])))
    a(pair("quay_wall_before", "quay_wall_reflect", "today", "reflection only (no band, no foam)", sub="cost"))
    a(question("reflect", "Reflected waves at walls", "Quay walls now; later the drydock (0641) and canal walls (0631).",
               [("A", "A – mirrored rows at walls (R 0.9, read by everything that reads the sea)", True),
                ("none", "None – the sea in front of a wall stays the open sea", False)]))

    # ---- 4 shore -----------------------------------------------------------------------------------------------
    a("<h2>4 · A shore</h2>")
    a(card(ul([
        "<b>Prototype</b> (<code>proto.shore</code>), on a plain 1:12 sand slope: Geometry Nodes cast a ray down from "
        "each sea point to the beach and store the depth. The drawn waves are scaled by a shoaling gain (Green's law, "
        "up to 1.6) and capped at 0.78 × depth (the breaking limit), so they die on the sand instead of running "
        "through it; the water turns see-through with depth (the app's own clarity sets how fast); a white surf band "
        "where the waves would break.",
        "<b>The run-up edge moves</b>: Stockdon et al. 2006 give the 2 % run-up for the sea state and the slope "
        "(North Sea type, 1:12: R2 0.94 m, set-up 0.34 m, swash 1.04 m); the edge goes up and down with the long rows' "
        "height at the shoreline, a quarter period late. Behind it: wet sand up to the reach, a glossy sheet just "
        "behind the moving edge and a lace of foam at the edge.",
        "<b>What a breaking wave would need</b>: a real plunging breaker is a shape the height field cannot draw (the "
        "crest overturns). A simulation (Blender's fluid, FLIP) costs minutes per frame, its own cache per shot and is "
        "a second water – ruled out. The cheap convincing version: (1) the white-water band as here, moving towards "
        "the beach with the crests; (2) a <i>made shape that rolls</i> – a lip profile swept along the crest lines "
        "where the height reaches 0.78 × depth, from 0597's wave-ray maps (piece E1), drawn by Geometry Nodes per "
        "frame from the same rows. Not prototyped here: it needs E1's crest lines first.",
        "<b>One sea:</b> the taper multiplies the same rows; a vessel or cable in the surf zone would read the tapered "
        "height (Drawn with a depth per point). The depth comes from the terrain (0571) – nothing stored.",
    ])))
    a(pair("shore_before", "shore_after", "today", "the shore prototype (with the light net)"))
    a(pair("swash_before", "swash_after", "today, the edge", "run-up edge, wet sand, sheet, lace"))
    a(clip("shore", "The beach's edge: today (left) and the shore prototype (right) – the run-up edge moves with "
           "the long waves"))
    a(question("shore", "The shore", "Its build belongs to 0597's shore pieces (E1–E3) and waits for 0571's terrain. "
               "The question is how much of this look goes in.",
               [("A", "A – this look (see-through by depth, height to 0.78 d, moving run-up, wet sand, sheet, lace) "
                 "in 0597's E2 / E3", True),
                ("AB", "A + a study of breaking waves (the rolling lip on E1's crest lines) after E1", False),
                ("later", "Later – no shore work before the terrain is there anyway", False)]))

    # ---- 5 light -----------------------------------------------------------------------------------------------
    a("<h2>5 · The light in shallow water – three ways</h2>")
    a(card(ul([
        "<b>The same see-through water</b> (the shore prototype on the Tropical type, 3–10 m deep) with four kinds of "
        "light on the bottom. 1920 × 1080, 24 samples, the times on the web machine.",
        "<b>Off</b>: shadow rays pass the water plainly – an evenly lit bottom.",
        "<b>Cycles' caustics as the app sets them for stills</b> (refractive caustics on): the light must find its "
        "way through the wavy surface by chance.",
        "<b>Shadow caustics (MNEE)</b>: a light's \"Shadow Caustics\", the sea \"Cast\", the bottom \"Receive\". "
        "Blender's manual: only refractive caustics in shadows, at most 6 casters, smooth normals only, <b>bump and "
        "normal maps are ignored</b>, volumes are ignored – the app's short waves are shading normals and the colour of "
        "the water is a volume, so MNEE sees only the long waves of the mesh.",
        "<b>The pattern from the Spec</b> (★): the light a sun ray brings to the bottom after the wavy surface bent it, "
        "worked out from the slopes of the same rows plus 40 short rows from the Spec's own spectrum tail (0.3–2 m): "
        "I = 1 / |det(I + β D H)| (β = 1 − 1/1.333, D = depth along the ray, H = the surface's curvature), "
        "kept to its mean for each depth. It rides on the water's shadow rays, so it falls on the bottom, on piles "
        "and on a hull's underside alike, and it moves with the same waves. No extra rays.",
    ])))
    a(card("<b>What came out</b>" + ul([
        "<b>Cycles' caustics</b> (stills): the bottom is lit only by light that finds its way through the waves by "
        "chance; at 24 samples the denoiser smooths that into an even, darker bottom – no net. In an animation frame "
        "the app switches caustics off, and the bottom lies in the water's shadow: dark blue, the clear water looks "
        "deep again.",
        "<b>Shadow caustics (MNEE)</b>: MNEE works only with a lamp, and the app's outdoor sun is the sky texture's "
        "sun disc – so the test adds a sun lamp aimed like the sky's sun (by hand, roughly: the glints moved) and switches "
        "the sky's disc off. Result: no net – a dark bottom with a few faint blotches – and the slowest of the four. The "
        "short waves that make the net are shading normals here, which MNEE ignores; the long waves of the mesh are too "
        "gentle to focus at 3–10 m. Using it would also mean lighting every outdoor scene with a lamp.",
        "<b>The pattern from the Spec</b>: the net, sharpest at 3–8 m as in nature (finding 6), the same in stills and "
        "animation frames, moving with the waves (clip below).",
        "<b>Cost</b>: most of the extra time is the see-through water itself: the bottom is now rendered at all "
        "(1.84 × here). Leaving the water body (a volume) out saved nothing. The light adds little on top: the "
        "pattern 1.18 ×, Cycles' caustics 1.35 ×, MNEE 2.0 ×. With the pattern on, the app's stills could switch "
        "caustics off too.",
    ])))
    a(pics(one("above_off", "Off", "h"), one("above_cycles", "Cycles' caustics (stills today)", "h"),
           one("above_mnee", "Shadow caustics (MNEE)", "h"), one("above_spec", "The pattern from the Spec ★", "h")))
    a("<h3>The same as an animation frame (caustics off, as the app renders animations)</h3>")
    a(pics(one("above_off_motion", "Off", "t"), one("above_cycles_motion", "Cycles' caustics – switched off in "
           "animation frames", "t"), one("above_spec_motion", "The pattern from the Spec – stays", "t")))
    a(pics(one("above_spec_ns", "The pattern on the North Sea type (rougher, darker water)", "h"),
           one("above_before", "today: opaque water, nothing of the bottom", "h")))
    a(clip("above", "3–10 m of clear water from above: today (left) and see-through + the light net (right)"))
    a(timing_table([("above_today", "today (opaque water)"), ("above_off", "see-through, light off"),
                    ("above_cycles", "+ Cycles' caustics (stills today)"), ("above_mnee", "+ shadow caustics (MNEE)"),
                    ("above_spec", "+ the pattern from the Spec"),
                    ("above_spec_novol", "+ the pattern, see-through without a water body (cheaper)"),
                    ("above_today_m", "today – animation frame"), ("above_off_m", "light off – animation frame"),
                    ("above_cycles_m", "Cycles' caustics – animation frame (switched off)"),
                    ("above_spec_m", "the pattern – animation frame")], "above_today", "above_today_m"))
    a(question("light", "The light in shallow water", "Only the pattern survives animation frames.",
               [("spec", "The pattern from the Spec (stills and animations alike)", True),
                ("cycles", "Cycles' caustics (stills only, as today)", False),
                ("mnee", "Shadow caustics (MNEE)", False),
                ("none", "No light net", False)]))
    a(question("clear", "See-through water where the bottom is in reach", "Today the sea is opaque everywhere; the "
               "seabed is only seen with the cut-away. A: the water turns see-through by its depth to the seabed (the "
               "app's clarity sets how far one sees). <b>It breaks the 1.3 × rule where the water is clear and shallow "
               "(1.7–2.3 × on the web machine)</b> – only you can say yes to that; deep sea costs nothing extra.",
               [("A", "A – see-through by depth (shallow water, beaches, a dock floor), slower there", True),
                ("none", "None – keep the opaque sea", False)]))

    # ---- 6 under water ------------------------------------------------------------------------------------------
    a("<h2>6 · Under water</h2>")
    a(card(ul([
        "From below a real surface shows the sky squeezed into a bright window (~97°, wider with waves) and, outside "
        "it, a mirror of the water below (section 7, #7). The bottom carries the moving light net; the water hazes "
        "with distance and light shafts hang in it.",
        "Today's sea from below: a black ceiling over sand lit as if in open air.",
        "With the shore prototype's water (the back faces turned, the see-through mix, the volume and the light net): "
        "the window, the net on the bottom, the haze. Light shafts are 0597's (+110–120 % render time there – a choice "
        "of its own). The water body, the hull and piles from below and the half-in view are 0597's piece F1 – this "
        "study's pieces join it.",
    ])))
    a(pair("under_before", "under_after", "today, under water", "with the shallow-water prototype"))
    a(clip("under", "Under water looking up: today (left) and with the shallow-water pieces (right)"))
    a(question("under", "The underwater camera", "0597's F1 builds the water body; the question is whether the "
               "light net and the see-through bottom go in with it.",
               [("A", "A – F1 together with the light net and see-through by depth (one owner)", True),
                ("F1", "F1 as 0597 planned it, the light net later", False)]))

    # ---- 7 findings ---------------------------------------------------------------------------------------------
    a("<h2>7 · What real water does at an edge (sources)</h2>")
    a('<p class="d">This session\'s network refused Wikipedia and coastalwiki.org: the facts were read in web-search '
      "results that quote those pages (each names its page). Blender's manual was read at docs.blender.org itself. "
      "The whole list with the manual's words on caustics: <code>tasks/0646/FINDINGS.md</code>.</p>")
    a(table(["#", "What real water does", "Source", "What it means for the app"], findings_rows()))

    # ---- 8 one sea, who gets what ---------------------------------------------------------------------------------
    a("<h2>8 · One sea, and who gets what</h2>")
    a(table(["Piece", "Vessel motion", "Cables", "Cut-away", "Wake / 0578 foam", "Stored in a project"], [
        ["Wet band", "the band is worked out in world space at the part's point: a hull riding the vessel's motion "
         "goes up and down through the drawn sea and the band follows", "–", "a part's material only; a cut face "
         "keeps it", "the wake's own small waves are not in the band", "one choice (on / off); the nodes are derived"],
        ["Edge foam", "the distance is read from the parts' places each frame (Collection Info) – follows the rig",
         "a cable down through the water is not a part of the rule (thin, moving): left out", "–",
         "0578 keeps its strip round floating models (its turquoise and wake); the lace sits at the hull itself; fixed "
         "piles get only the lace", "nothing (the parts are found by the rule)"],
        ["Reflected waves", "rows of the same Spec – Drawn must include them near the wall (W2)", "a cable at the wall "
         "reads them through Drawn", "–", "the wake ignores the wall", "nothing (the wall is the layout's edge)"],
        ["Shore", "a vessel in the surf zone reads the tapered height (Drawn with a depth per point)", "a cable "
         "lying on the seabed: unchanged", "the cut-away shows the same water", "–", "the terrain (0571); the maps "
         "are derived"],
        ["Light net", "–", "a cable under water gets the net on it (it is a shadow-ray effect)", "the cut-away's water "
         "box: the same net", "–", "nothing"],
        ["See-through by depth", "–", "cables under water show through", "the cut-away still cuts", "the turquoise "
         "of 0597's wake stays on top", "nothing (clarity is today's choice)"],
    ]))
    a(table(["Who", "Gets"], [
        ["<b>Sea lane</b>", "W1 the waterline on structures, W2 reflected waves, W3 see-through + the light net"],
        ["<b>0597's E (shore) / F1 (under water)</b>", "E2 / E3 take the shore's look (section 4); F1 is built with W3 "
         "or right after it (one owner of the water's material)"],
        ["<b>0631</b> water on terrain (ponds, lakes, rivers)", "W3's see-through and light net (a lake is shallow and "
         "clear), the shore's run-up band and wet soil (calm water: a narrow band), W1's band on bridge piers and canal "
         "walls, W2 for canal walls; it must stay the same water as the sea (one material, the Spec of the lake's own "
         "small waves)"],
        ["<b>0633</b> a realistic outdoors", "the shore band and the light net are its \"water that looks real\"; wet "
         "sand / wet soil as a ground material where the ground meets water"],
        ["<b>0638</b> backgrounds fix pack (the quay)", "its new quay names its wall line for W2; its concrete gets "
         "W1's band (nothing to do if W1 is in first)"],
        ["<b>0641</b> drydock", "a flooded dock: W1 on the dock walls and the ship, W2 off the walls (nearest wall only), "
         "W3 for the dock floor seen through calm water"],
        ["<b>A later beach / landfall background</b>", "the shore (0597 E + this look) and the breaking-wave study"],
    ]))

    # ---- 9 numbers ----------------------------------------------------------------------------------------------
    a("<h2>9 · Numbers</h2>")
    a('<p class="d">The timing run: web machine (4 cores, no graphics card, Cycles on the processor, 4 threads), '
      "960 × 540, 16 samples, the denoiser on, frame 36 (the crane-on-water case frame 1), every case rendered twice "
      "with today and the prototypes alternating and nothing else running; the mean is shown, ± = the two renders' "
      "spread. Set-up = putting the nodes in (Python, once, at Build). The pictures on this page are separate 1920 × "
      "1080, 24-sample renders (2–5 min each on this machine, so 1920 px + 100 % crops throughout).</p>")
    a(card("<b>What the numbers say</b>" + ul([
        "The waterline pieces fit the 1.3 × rule in their light form: 16 of the sea's rows in the wet band and in the "
        "reflection's shading (the reflection's geometry keeps its own rows). Quay 1.19 × (still) and 1.24 × "
        "(animation frame), quay wall 1.21 ×, hull 1.04 ×, pile 1.07 ×. With all 64 rows: 1.46–1.49 × on the quay.",
        "The reflection is the dearest piece (1.21 × on the quay with 64 rows), the edge foam the cheapest (1.02–1.06 ×). "
        "Foam by occlusion (AO) would cost 1.39 ×.",
        "See-through shallow water costs 1.7–2.3 × where it is shallow and clear – the bottom, the light and the haze are "
        "rendered at all; leaving the water body out saved nothing. The light pattern adds 1.12–1.20 × on top.",
        "Setting the pieces up (Python, once per Build): 0.3–4 s for the light waterline pieces; 17–21 s for the shore "
        "(the light pattern's means by depth, worked out from 20,000 points – a build would keep them as a table per "
        "ocean type: 0 s). Memory: + 0–60 MB.",
        "Playing: a frame change on the quay 13.6 → 21.1 ms (the reflection's and the foam's Geometry Nodes); on the beach "
        "30.9 → 53.4 ms (the depth rays) – a build reads the depth once, not every frame. The pile went 28.5 → 23.1 ms "
        "because today's hull-foam patch under the crane was left out.",
    ])))
    a(timing_table([("quay_bft5_today", "Quay Bft 5 – today"), ("quay_bft5_wet", "wet band (64 rows)"),
                    ("quay_bft5_foam", "edge foam"), ("quay_bft5_reflect", "reflection"),
                    ("quay_bft5_all", "all three (band 64 rows)"), ("quay_bft5_all16", "all three (band 16 rows)"),
                    ("quay_bft5_lite", "all three, light: band 16 rows, reflection's shading 16 rows ★")],
                   "quay_bft5_today"))
    a(timing_table([("quay_wall_today", "Quay wall close – today"), ("quay_wall_all", "all three (64 rows)"),
                    ("quay_wall_all16", "all three (band 16 rows)"),
                    ("quay_wall_lite", "all three, light (band 16, reflection's shading 16) ★")], "quay_wall_today"))
    a(timing_table([("hull_close_today", "Hull close – today (with the strip)"),
                    ("hull_close_nostrip", "today's strip hidden"), ("hull_close_all", "band (64) + foam, no strip"),
                    ("hull_close_all16", "band (16) + foam, no strip")], "hull_close_today"))
    a(timing_table([("pile_close_today", "Pile close – today"), ("pile_close_nostrip", "today's strip hidden"),
                    ("pile_close_wet", "wet band (64 rows)"), ("pile_close_wet16", "wet band (16 rows)"),
                    ("pile_close_foam", "edge foam"), ("pile_close_all", "band (64) + foam"),
                    ("pile_close_all16", "band (16) + foam")], "pile_close_today"))
    a(timing_table([("foot_today", "Crane on the water – today (its foam patch)"),
                    ("foot_nostrip", "patch hidden (the rule gives none)"), ("foot_ao", "edge foam by occlusion (AO)")],
                   "foot_today"))
    a(timing_table([("shore_today", "Beach – today"), ("shore_off", "the shore, light off"),
                    ("shore_spec", "the shore + the pattern"),
                    ("shore_spec_novol", "the shore + the pattern, no water body (cheaper)")], "shore_today"))
    a(timing_table([("under_today", "Under water – today"), ("under_spec", "the shallow-water pieces")],
                   "under_today"))
    a(timing_table([("quay_bft5_today_m", "Quay Bft 5 – today, animation frame"),
                    ("quay_bft5_all16_m", "all three (band 16 rows), animation frame"),
                    ("quay_bft5_lite_m", "all three, light, animation frame ★")], "quay_bft5_today_m", "quay_bft5_today_m"))
    a("<p>Frame change without a render (the sea's Geometry Nodes worked out again, as while playing): quay "
      "%s → %s (band + foam + reflection); pile %s → %s; beach %s → %s (the shore's depth rays + taper).</p>"
      % (pb("quay", ""), pb("quay", "wet,foam,reflect"), pb("pile", ""), pb("pile", "wet,foam,nohullfoam"),
         pb("shore", ""), pb("shore", "shore,light_spec")))
    a(card("<b>What to measure on your PC (RTX 3090)</b>" + ul([
        "The quay picture at Bft 5 with and without the waterline pieces, as a still and as an animation frame – the "
        "ratio, not the seconds, is what matters (the graphics card evaluates the band's sines much faster than the "
        "processor; the ratio may well be lower).",
        "The light: Cycles' caustics against the pattern from the Spec on a clear-water picture – how much the "
        "caustics cost on the card and whether they are still noisy at your sample count.",
        "Playing the quay scene in the view (frames per second) with and without the edge foam.",
    ])))

    # ---- 10 build tasks ------------------------------------------------------------------------------------------
    a("<h2>10 · Build tasks (ranked)</h2>")
    a(table(["#", "What", "Files", "Model · effort", "Waits for"], [
        ["W1", "The waterline on structures: the wet band from the sea's 16 strongest drawn rows (film, drips, reach); "
         "the edge-foam lace round parts that go down through the water, by sea state; none under a machine on the "
         "plane; one switch", "new <code>blender/sea_edge.py</code>; one hook in <code>surroundings.py</code> (the "
         "sea's foam mask); <code>marine_looks.py</code> (the band beside the splash zone); <code>core/sea.py</code> "
         "(<code>edge_rows</code>)", "Opus · High", "0578 merged (the same foam code)"],
        ["W2", "Reflected waves at walls: mirrored rows near a layout's wall (the geometry rows' twins in the drawn sea, the "
         "16 strongest rows' twins in the shading), in the drawn sea and in "
         "<code>Drawn</code> (vessel motion, cables, floaters read them)", "<code>core/sea.py</code> (walls in Spec / "
         "Drawn), <code>surroundings.py</code> (the sea's rows), the layouts' wall lines (QUAY; 0638's and 0641's)",
         "Opus · High", "W1 (same files)"],
        ["W3", "Clear shallow water and the light net: see-through by depth to the seabed, the pattern from the Spec "
         "on the water's shadow rays (short rows from the Spec's tail, the means by depth as a curve)",
         "<code>core/sea.py</code> (short rows, pattern means), <code>surroundings.py</code> (the water's material), "
         "<code>render.py</code> (no caustics needed where the pattern is on)", "Opus · High",
         "your yes on its cost (section 5); with 0597's F1 or right before it"],
        ["E+", "The shore's look in 0597's E2 / E3: taper to 0.78 d, see-through by depth, surf band, the run-up edge "
         "(Stockdon), wet sand, sheet, lace", "0597's <code>blender/shore.py</code>; the terrain's material (0571)",
         "Opus · High", "0597 E1, 0571 O1 / O5"],
        ["S", "Study: breaking waves – a rolling lip on E1's crest lines, by Geometry Nodes from the same rows",
         "<code>tasks/</code> only", "Opus · High", "E1"],
    ]))
    a(tick("W1", "the waterline on structures", "wet band + edge foam (section 2)"))
    a(tick("W2", "reflected waves at walls", "section 3"))
    a(tick("W3", "clear shallow water + the light net", "sections 5, 6"))
    a(tick("E+", "the shore's look into 0597's E2 / E3", "section 4"))
    a(tick("S", "study: breaking waves", "after 0597's E1", star=False))
    a('<h3>Notes</h3><textarea id="notes" placeholder="anything else for the lead"></textarea>')
    return "".join(S)
