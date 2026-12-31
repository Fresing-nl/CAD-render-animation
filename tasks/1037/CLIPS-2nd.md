# 1037j – A look at two clips • 31 December 2026

Second AI, Codex (GPT-6). The task row calls for GPT-6.3 Astra · Medium. Medium suits this review. The exact picker setting is unavailable here. Findings only, no tests. The owner gives the OK.

## 0898c – Jets and sprays

**Take one more close look at the wall and the falling end of the jet.** Keep the broad arc and the wet road. I would ask for a short second cut before changing the flight calculation.

Owner – “Looks pretty decent, have ChatGPT check the video out and see if it has something that is wrong.”

**Source** – `tasks/0898/jets_clip.mp4` on `claude/happy-bardeen-5xfn4a` at `076891601cf56677090a9a0b11538769e45728f1`. 768 × 432, 25 fps, 9.76 s. Whole sequence in order, then numbered contact sheets of every frame, with full-size frames and crops at the changes. First frame 0, last 243. Times count from the start of this edit.

| Seconds | Frames | What to look at, worst first | Confidence |
| --- | --- | --- | --- |
| 1.80–2.40 | 45–60 | At 49 white water crosses the blue face and continues to the right. By 53 the face hides the stream and a dark patch shows high on the right. At 56–60 its stepped lower edge hardly moves. I cannot follow a splash back off the face, a run down to the foot or water collecting there. The cut gives the exposed patch only about 0.3 s. | Clear visibility problem. The earlier stream may be in front of the box. No proof of penetration. |
| 5.40–5.68 | 135–142 | Follow the falling end past the horizontal pipe. At 137–139 several bright, separated bands cross it like rungs. The gaps are much more regular than the ragged edges above. They make a steady supply look pulsed. | Clear bands, uncertain cause. The apparent hook can come from looking along a swinging jet. |
| 2.44–4.84 | 61–121 | Under the right rear light, a thin outer stream and a separate upright tuft of splash stand away from the centre at 61 and 120. The bright groups change width while the wet strip behind stays almost ruler-straight. The road looks evenly painted right up to the edge. | Moderate. A continuous wet lane is right. I see no proof of missing water between outlets. |
| 4.88–7.28 | 122–182 | The foreground cloud hides its source for much of the shot. At 138 the bright roof stream draws the eye. At 160 the stand is clearer but the nozzle still blends into the cab. The cloud shifts across the truck, with no reference for wind direction. | Certain about framing. Cannot identify a wind error. |

### What to keep and what the numbers say

- The near stream stays thin, opens into strands and fans out into drops. Compare 6, 35 and 160. The old landing remains shiny after the stream moves away at 49–60. The bar leaves a connected darker strip. At 183–243 the stream stays visible between blue flashes and the spray picks up their colour.
- For scale, the branch example uses a 6° lift and the monitor preset of 3,000 L/min at 8 bar. That gives 38.8 m/s and an effective round opening of about 41 mm from flow divided by speed. In still air ignoring drag, the centre rises about 0.84 m above the outlet before falling. A shallow start fits. The low view along the sweep exaggerates the bend. These are example estimates, not measurements from the film.
- The model draws a 54 mm inside diameter at the lip. A smaller effective opening is possible. Check the actual setting before resizing the water. The example blends breakup from about 3.7 to 23 m along the stream (260 openings × 0.35 to 2.2). That is a drawing choice. No scale in this cut proves the exact distance, speed or throw. See `tools/make_test_jets.py` lines 76–77, `fresing_render/core/jets.py` lines 57, 111–123, 227–242 and 688–697 on the clip branch.

### Round 2, in order

1. **Show one complete hit.** Keep the nozzle, near corner and foot of the container in a fixed three-quarter view. Start dry, sweep onto the face, hold, turn off and stay another two seconds. Compare [Unifire’s façade demonstration](https://unifire.com/flameranger-xt-demonstration/). A solid face stops the incoming core. Spray fans back and sideways, then gravity draws narrower trails down to the ground. If those effects are missing, use the same first contact for the end of the jet, splash, wet mark and start of runoff. Feed the puddle where the trails arrive. Check from the side before calling this a leak.
2. **Separate the breakup from the swing.** Show a steady broadside pass with distance marks and the actual pressure, flow and opening, then swing at the same setting. Real water leaves in a connected stream and sheds uneven strands and fine spray while heavier drops keep travelling. If the bands persist, stagger the release times across strands and overlap the fine drops between groups. Check the bar at the same time. Its tufts and the bands could share the way drops are grouped for drawing. The straight wet edge is a separate issue. Compare [ETT’s low rear bar demonstration](https://ett.com/news/76000l-water-truck-full-spray-system-performance-demo). Let neighbouring fans overlap and build the road stain from their landings, thinning towards the outer edge. Keep this truck’s own width.
3. **Isolate the mist.** Turn off the roof stream for this shot. Put the nozzle against a dark background, show still air then a marked crosswind, and hold after shutoff. Fine droplets should drift farther sideways and linger longer than the heavy ones. [BossTek’s DB-30 footage](https://bosstek.com/products/cannons/db-30/) illustrates the cloud only, as its fan adds thrust. The example sets the stand to Cone (`jets_example.py` lines 48–56). Identify the actual preset on screen if this cut is meant to demonstrate Mist.

The wall and mist share a camera problem. Resolve that first. The clip also skips a complete start, shutoff and dribble. It cannot settle the worker’s reported fast moving obstruction, high pressure or timing limits. The maker links are visual references for the next comparison, with no claim of matching flow or equipment.

## 0898b – Fill, carry, empty • awaiting the owner’s clip

Owner – “It is a decent test but far from good. Maybe ChatGPT should take a look at the video.”

The brief and the report on `claude/sleepy-carson-atg0kp` at `a48321052` are available. The private film was absent from this chat. No frame verdict yet. The worker reports less than 0.00001 m³ lost in the example and lists dust as absent. Neither tells us how much material appears to move on screen.

For the review, follow one load from the cut to the bucket, bed, falling stream and settled heap. Compare like volumes at the same looseness and include residue and material in flight. Then check slide angle and settling by material, machine response under load, dust, the mixer pour and the last-to-first frame. Set the order of fixes and group causes once the film is available.
