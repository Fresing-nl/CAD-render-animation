# 1024d · Telehandlers and lifts for people · 0891d round 2

## Where the mechanism breaks

Detached `claude/amazing-newton-jpvler` at `9aed17555`. O = opened and inspected, W = worked out from that evidence, S = search result only, G = suggested design or estimate. Paths below start at `fresing_render/core/vehicles/`, usually `machine_parts/`. Distances in mm.

**1 · The platform control cable stops on the last moving arm.** O · `scissors.py:116–132,213–220`, `scissor_electric.py:365–391`. Follow the left-hand cable on `scissor_6m` up the three Xs. The joint loops get it to 3a. Its last straight ends 100 short of the rear roller. Only an even stack gets the final loop to the platform. The box on the sliding deck has a separate tail that ends 50 above the main floor, 20 above its tread. There is no take-up for the 910 slide.

W · With lift stroke u from 0 to 4,750, sin θ = (271.5 + u)/5,400. The last cable centre ends 50 + 100 sin θ + 24 cos θ below the main floor, **79 to 152** down across the stroke. Deck travel adds another independent displacement. This is a missing connection even if the whole arm counts as attached. Take the lead across to the fixed upper pivot, then through a protected sliding return under the deck. Check odd stacks on the wider and rough machines too.

W · Same calculation (floor offset + 100 sin θ + 0.30 × arm depth × cos θ), lift at bottom / half / top, deck anywhere. Using the rows in `machine_kinds/scissors.py:16–30`, rounded to a mm, the 6 gives 79 / 120 / 152, electric 10 gives 116 / 152 / 180 and rough 10 and 16 give 178 / 211 / 229. Even stacks do get a top loop. The short lead on the electric slide still needs to get back to the fixed deck.

**2 · The moving deck cuts through a harness eye.** O/W · `scissor_electric.py:304–336,365–379,397`, `_people.py:123–129`. Inspect Close-up, left side of the 6, x measured back from the fixed front edge. The forward fixed eye is 545 back, 56 in from the edge, 85 up. Its 50 × 50 × 6 plate spans 31–81 in and 55–61 up. The sliding toe strip occupies 52–55 in from the same edge, from 4 up to near the top of the toe board. It passes through **all 3 mm** of its own thickness in the plate. It also clips the Ø11 loop by 4.5 at the nearest face. The strip spans x = slide − 1,000 to slide. Full plate overlap until slide 430, partial to 480, clear thereafter. At 425 the rear upright (x = slide − 970, 78 in, radius 16.5) also runs through the plate. Lift does not alter this. Move the anchorage out of the sliding lane and tie it into the fixed frame. The other fixed eye, 1,522 back, clears the slide but its plate underside is **55 above** the main tread, at least 53 above the ribs. It is also 1 clear of the inward toe lip in plan. The slide's own eye is 25 above its tread. Do not fasten a fall restraint to a thin toe strip.

**3 · The front stabiliser pin has a loose cheek.** O/W · `machine_looks/telehandler_site.py:360–377` reused by `telehandler_17.py:457–482`. On the left of `site_17m` look along the foot pin. Sole x = 765…1,145, rear LEG FOOT EAR 732…748, front ear 956…972. **17 air** axially between rear ear and sole. The pin passes through the ear but the ear cannot transfer load to the sole there. Same on the right, and at every 0–100% setting since both are in the foot. The common shift on the 14 changes neither gap. Extend the sole back under both ears, check against the tyre before adding a gusset.

**4 · Four loaded feet slide inwards.** O/W · `fold_lift.py:205–220,233–257`, `spider.py:31–33`, `trailer_lift.py:31–32`, `tele_turning.py:20–22,298–331`, `machine_kinds/telehandlers.py:26–28`. Watch a front foot against a mark on level ground. The spider/trailer finishes yawing by 45%, reaches full leg length by 70% and touches at 70%. The rotating handler finishes extension at 70%, touches at 78%. Thereafter the soles stay level at ground height but carry their pins inwards. At fixed length L and vertical pin separation h the horizontal span is √(L² − h²). Before contact there is no ground constraint. After contact h grows linearly and span falls continuously. Each opposite foot mirrors this, so chassis translation cannot cancel it.

| Start, all four feet | L | h at touch → raised | Span at touch / halfway through jacking / raised | Scrub per sole |
|---|---:|---:|---:|---:|
| Spider 17 | 1,330 | 440 → 690 | 1,255 / 1,204 / 1,137 | 118 |
| Spider 23 | 2,595 | 480 → 760 | 2,550 / 2,520 / 2,481 | 69 |
| Spider 30 | 2,250 | 520 → 800 | 2,189 / 2,151 / 2,103 | 86 |
| Trailer 12 | 1,385 | 290 → 380 | 1,354 / 1,344 / 1,332 | 22 |
| Trailer 15 | 1,635 | 290 → 380 | 1,609 / 1,600 / 1,590 | 19 |
| Rotating 16 | 2,469 approx. | 490 → 690 | 2,419 / 2,397 / 2,370 | 49 |
| Rotating 21 and 25 | 3,166 approx. | 490 → 690 | 3,128 / 3,111 / 3,090 | 38 |
| Rotating 30 | 3,342 approx. | 490 → 690 | 3,306 / 3,290 / 3,270 | 36 |

W · This motion requires slip or compliance. It cannot represent fixed planted feet. On telescoping legs reserve the last part of the stroke for jacking to a fixed footprint. On a one-piece leg show a sliding shoe or a vertical jack if a planted sole is wanted. A pin that only rotates does not supply that translation.

**5 · The chain adjusters occupy the hydraulic block.** O/W · `telehandler_17.py:374–390` retains `machine_looks/telehandler_site.py:644–648`. Look into the rear aperture along the raised or lowered site boom. Coordinates from pivot, z relative to the box axis. Both Ø26 CHAIN ANCHOR studs at y ±55, z −80 run from x −10 to 300. New solid HOSE BLOCK spans x 50…110, y ±110, z −115…15. **60 of each stud** and both sets of hex nuts occupy it. The block also enters the old CHAIN PLATE by 10 along x. No relative motion. Put the block above the through-studs, leave socket access and take the chains forward. The present three internal hoses finish at x 1,600. They stay on the outer member even as the last member advances 10,590 on the 17. The actuator drives No. 2 only. The other sections each gain 3,530 relative to their parent with no intervening chain or drive drawn.

**6 · The boom pads are buried in the steel.** O/W · `lift_turntable.py:724–775`, `_tele.py:29–65`. Straight 20, first mouth. h = 400, w = 290, t = 14. The next h = 336.5, w = 235.4. The code sizes the pad from the outer skins and takes 96% of the difference per side. In the top gap 31.75 the pad ends 0.635 inside the outer skin, hence **13.365 into the 14 wall**, with 0.635 air to the slider. Side equivalent **13.454**. Applies on the flats over 43 of the pad's 50 length before the lip, for every raise, extension and slew. Measure from the bore, retain a fastener seat and a small running clearance. The site family uses a different profile and a separate pad calculation.

These are measurements of the drawing and its joint laws, not load ratings. Checked against `tasks/0891/REPORT-0891d.md` and the five family REF files. The agreed silhouettes, exceptions on old sizes, custom-size steering touch, fixed gates and trays, and absence of working capacity charts stay on the earlier list. No test suite run.
