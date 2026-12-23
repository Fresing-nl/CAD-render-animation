# 0646 – Study: the water at the edge – where the sea meets a wall, a hull, a pile or a shore; shallow water and its light (findings + prototype + pick page)

**PICKED by the owner, 23 Dec 2026: all ★ → 0864 (the shore: 0842b, c).**

**Who:** worker · **Status:** done – findings (pick page `tasks/0646_page/`) · **Branch:** `claude/friendly-meitner-szh49p`
**Started by:** lead, 10 Dec 2026 (owner 22:36 + "Go" 22:57) · **Model:** Opus · effort High
**Area:** findings only: this file (report), `tasks/0646/` (scripts, measurements), a pick page `tasks/0646_page/`
(index.html + img/, short clips). Every push `[skip ci]`, touching only these and this task's TASKS.md row. **No
change to `fresing_render/`** – prototypes patch the app's own sea at run time in a script (as `tasks/0570/fixes.py`).
**Not:** the open sea's waves, types and Hs / Tp (0401–0405, 0554 – done); vessel motion on the new sea (0403);
vessels that travel and their wake (study 0597, running – read its report if it is out, do not redo it); the hull
foam's outline per floating model (0578, finishing – read its result); ponds, lakes and rivers on terrain (0631 – but
say what it can reuse from here); the private cable-lay kit (never attached, CLAUDE.md 6).

## The owner's words (10 Dec 2026, lead chat 22:36)

He showed a commercial Blender water add-on (layered water with caustics and foam, shore run-up, breaking waves) –
**as inspiration only: "not to directly use or copy them".** Earlier wishes that belong here: breaking waves and a
good underwater camera (23 Nov), a beach / landfall background (0311), "water that looks real" (0633's note).

**Rule for this study:** never install, buy, open or read that add-on or any other add-on's code or node groups. Its
public product pictures may be looked at to see what users expect. Everything here is built on the app's own sea
(`core/sea.py`'s `Spec`) and Blender's own manual.

## What the app has today (lead's list from TASKS.md, 10 Dec – check each against the code first)

- The sea is one description (`core/sea.Spec`: 64 rows with their own ω for depth and current, 11 ocean types, the
  fine FFT tiles of 0404, the curved horizon of 0405); the vessel's motion, cables and the wake read the same sea –
  **whatever this study proposes must stay one sea, never a second water beside it.**
- Foam: white caps from the Spec, a foam strip round floating models (0576 / 0578), the wake's foam. Study 0570's
  fault on the Sea background: "a white foam patch round the machine's foot reads as snow or ice"; a machine in open
  sea stands on nothing.
- Below the surface: seabed, water depth, clarity, the cut-away (0081, 0196); marine growth and a splash zone on
  parts (`marine_looks.py`, the waterline as `fr_waterline_z`).
- Where water meets the built scene today: the quay wall, the vessel deck's hull, the demo's monopiles – a plain
  intersection, nothing happens there.
- Light: stills render with Cycles' caustics switches on, animation frames with them off (`render.MOTION`, measured
  44 % less time); study 0151 expected stills to be 20–40 % faster without. Nobody has looked at what those switches
  really give under water or through shallow water.
- Rules that bind a later build: ≤ ~1.3 × today's render time unless the owner says yes; works with "Auto Run Python
  Scripts" off (simple-expression drivers, Geometry Nodes, no Python while playing or rendering); a project stores
  choices only; the Sea lane owns the sea in `blender/surroundings.py`.

## Do

1. **Today's edges, judged honestly** with pictures (stills and a short clip each) on invented models only: the quay
   (calm and Bft 5), the vessel deck's hull at the waterline, a monopile / transition piece (the public demo's park),
   the seabed seen through 3–10 m of clear water from above, the same from an underwater camera looking up, a sloping
   shore (make one from simple shapes – there is no beach yet). Per picture: what reads as fake, in a table with a
   fix and its cost.
2. **What real water does at an edge – findings with sources** (photos and oceanography texts read at their source;
   say which): the wet band and its darker, glossier material above the waterline; waves reflecting off a wall
   (the choppy pattern in front of a quay); the rise and fall on a pile, the thin foam line and its trail down-current;
   run-up and backwash on a slope, the wet-sand sheen; shoaling (waves shorten and steepen as the depth falls – the
   Spec already carries depth); where and how waves break; foam's life (made, stretched, fading); the look of shallow
   water (the bottom's colour through the water, the bright moving net of light on the bottom and on a hull's
   underside).
3. **Prototypes with before / after and numbers** – at least:
   - **the waterline on a structure**: a wet band that follows the drawn sea's height at that spot (the Spec's `Drawn`
     at the wall), foam only where a structure really meets the water – and none under a machine that stands on the
     water plane by mistake;
   - **reflected waves in front of a wall** (a mirrored share of the Spec's rows near the wall – cheap, still one sea);
   - **a shore**: the sea meeting a slope – depth fade, shoaling from the Spec, a run-up line that moves with the
     waves, the wet band behind it, foam; say plainly what a *breaking* wave would need (a simulation? a made shape
     that rolls?) and what a cheap convincing version is;
   - **the light in shallow water** – compare at least three ways, each with render time on the web machine and a
     picture: Cycles' own caustics as the app sets them today; Cycles' shadow caustics (the light / object switches –
     read Blender 5.2's manual for what they can and cannot do); a **light pattern worked out from the Spec itself**
     and laid on the bottom and on hulls (moves with the same waves, no extra rays). Say which survives animation
     frames (where the app switches caustics off) and the 1.3 × rule;
   - **an underwater camera** that looks right: the surface from below (the bright window overhead), the haze with
     distance, light shafts – what today's clarity settings give and what is missing.
4. **One sea:** for every prototype say how the vessel's motion, the cables, the cut-away, the wake and 0578's foam
   keep working, and what it stores in a project (choices only).
5. **Who gets what:** which results are Sea-lane tasks, which feed 0631 (water on terrain), 0633 (a realistic
   outdoors), 0641 (the drydock's water and wet walls), 0638 (the quay) and a later beach / landfall background.
6. **Numbers:** build time, render time and memory before / after per prototype (the web machine: 4 cores, no graphics
   card – say so; the times only compare); what the owner should measure on his RTX 3090.
7. **Build tasks:** a ranked table (what, files, model · effort, what it waits for).
8. **A pick page** `tasks/0646_page/index.html`: before / after per edge (click-to-zoom), a clip where motion is the
   point, an explanation per choice, **radios with ★ on your recommendation and a Copy bar** (`0646 pick: …`), fixed
   light colours (`:root{color-scheme:light}html,body{background:#fff}`), checked headless at 1280 and 390 px.
   Pictures 1920 px + 100 % crops where one render takes ≤ ~6 min on the web machine, else 1280 px + crops (say
   which); clips small and short.

## Done when

- [x] today's edges judged with pictures; the findings with their sources
- [x] the prototypes with before / after, clips and numbers; the three ways of shallow-water light compared
- [x] "one sea" answered per prototype; who gets what; the ranked build-task table
- [x] the pick page with radios + Copy bar; report "In short" + "Open points"
- [x] TASKS.md: this row "done – findings (pick page `tasks/0646_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10–11 Dec 2026, branch `claude/friendly-meitner-szh49p`. Findings only: no
file of `fresing_render/` changed; the prototypes patch the app's sea at run time (`tasks/0646/proto.py`). The
commercial add-on was never installed, opened or read.

**In short:**
- **Today's edges** (section 1 of the page): a plain cut where the sea meets the quay wall, the hull and the pile;
  today's hull-foam strip reads as a grey sheet, and it also puts a white patch round the crane on the water plane; on
  a beach the sea stands as a 1–2 m blue wall on the sand; from under water a black ceiling over sand lit as in open
  air; from above, the bottom of shallow water is not seen at all.
- **The waterline (W1, recommended):** a wet band from the sea's own rows at each point of the part (a fresh film, drips,
  a lighter band up to the reach of recent crests), plus a lace of edge foam only round parts that go down through the
  water (Geometry Nodes, by distance). One sea: the band reads the same rows the sea draws. Light form (16 strongest
  rows): **1.04–1.24 ×** today – inside 1.3 ×.
- **Reflected waves at a wall (W2, recommended):** a mirrored copy of the Spec's rows near the wall, R 0.9, fading over
  1.5 wavelengths – the cross-hatch of a real quay comes out by itself. Costs 1.21 × with all rows (included in the
  light form above).
- **Shore (E+ into 0597's E2 / E3):** depth per point by rays, waves taper (capped at 0.78 × depth), see-through
  water, surf band, the run-up edge from Stockdon (North Sea type: R2 0.94 m), dark wet sand and a glossy sheet.
- **Light in shallow water, three ways (+ MNEE):** today's "off" is pale with no net; Cycles' caustics give a darker,
  smooth bottom with no net and are switched off in animation frames anyway; MNEE does nothing with the app's sun (the
  sky's disc, not a lamp) and, with a lamp added, gives faint blotches at 2 × the cost; **the pattern worked out from
  the Spec itself on the water's shadow rays** gives a clear net that survives animation frames, for 1.12–1.20 × on
  top of see-through water. Recommended.
- **The cost that breaks the rule:** see-through shallow water (the bottom rendered at all) costs **1.7–2.3 ×** where
  the water is clear and shallow, nothing where the sea is deep. **That needs the owner's yes** (question "clear" on
  the page); W3 waits for it.
- **Build tasks, ranked:** W1 waterline (waits for 0578), W2 reflected waves (after W1, same files), W3 clear shallow
  water + the light net (your yes; with or before 0597's F1), E+ the shore's look (in 0597's E2 / E3), S a study of
  breaking waves (after E1, not starred). Who gets what: section 8 (Sea lane, 0597 E / F1, 0631, 0633, 0638, 0641).
- **Pick page:** `tasks/0646_page/index.html` – 7 questions with ★ on the recommendation, 5 build-task ticks, Copy
  bar (`0646 pick: …`), 6 before / after clips.

**Tested and measured** (web machine, 4 cores, no graphics card, Cycles on the processor; invented models only – the
test crane, an invented monopile, an invented 1:12 beach; the app as on `main` 10 Dec):
- Timing: 960 × 540, 16 samples, denoiser on, every case rendered twice with today and the prototype alternating and
  nothing else running; the mean counts (spread ≤ 0.5 s). Quay Bft 5: today 14.8 s; wet band 1.12 ×, edge foam 1.02 ×,
  reflection 1.21 ×, all three 1.49 × (64 rows) / 1.35 × (16) / **1.19 ×** (light: band + reflection shading 16 rows);
  animation frame 1.24 ×. Quay wall: 1.46 / 1.33 / **1.21 ×**. Hull close: 1.07 / 1.04 ×. Pile close: 1.22 / 1.07 ×.
  Foam by occlusion (the alternative): 1.39 ×. Shore 1.72–1.94 ×, under water 2.26 ×, from above: off 1.84 ×,
  Cycles 2.49 ×, MNEE 3.74 ×, the pattern 2.17 × (all against today's opaque water).
- Set-up (Python, once per Build): 0.3–4 s for the light waterline; 17–21 s for the shore (a build keeps the light
  pattern's means as a table per ocean type: 0 s). Peak memory + 0–60 MB at 960 px (~800–940 MB in all).
- Playing, one frame change: quay 13.6 → 21.1 ms, pile 28.5 → 23.1 ms (today's hull-foam patch left out), shore
  30.9 → 53.4 ms (depth rays; a build reads the depth once).
- Pictures 1920 × 1080, 24 samples (2–7 min each); clips 480 × 270, 48 frames, 12 samples, animation settings.
- The page checked in Chromium at 1280 and 390 px (`tasks/0646/check_page.js`): no sideways scroll, no broken
  picture, no script error, the Copy line follows every radio and tick, the big view opens.
- Two faults found and fixed during the work: the sea's place was read before Blender had worked it out (the
  first after-pictures had the band in the wrong place; re-rendered), and the first timings ran beside other renders
  (all numbers above come from the clean run).

**Open points / follow-up tasks:**
- **Owner's yes needed** on see-through shallow water (1.7–2.3 × where clear and shallow) – W3 waits for it.
- Nothing measured on a graphics card: the owner's RTX 3090 may give other ratios (the page's section 9 says what to
  compare).
- Sources were read through web-search results (Wikipedia and coastalwiki.org are refused by this session's network);
  each finding names its URL. Blender's manual was read directly.
- MNEE's lamp was aimed like the sky's sun by hand; a closer aim would not change the verdict (no net, 2 × cost).
- The North Sea type's shore water may look too clear; W3 / E+ should tie clarity to the ocean type.
- The wet band's reach at a reflecting wall (× 1.9) is to be capped at the wall's height in W1 / W2.
- Breaking waves were not prototyped (they need 0597's E1 crest lines): study S.
- 0578 (its foam rule: no ring round fixed piles) is not on `main` yet – W1 waits for it; 0597's report is still on
  its branch.
