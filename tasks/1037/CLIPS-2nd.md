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

## 0898b – Fill, carry, empty • 1 January 2027

**Round 2 needed.** Start at frame 70. Two long strings and a hanging sheet of wet sand make the bucket look as if it has already lost a load. It then pours a second thick sheet into the truck. The pictures alone cannot establish a volume error.

Owner – “It is a decent test but far from good. Maybe ChatGPT should take a look at the video.”

**Source** – private clips repository, `0898b Fill carry empty.mp4`, main at `aa3f392`, 960 × 480, 16.08 s. Whole sequence in order, then numbered sheets of all 201 pictures and larger views of the transfers. Numbers below are the uploaded film’s frames 0–200 at 12.5 fps. Multiply by 0.08 for seconds. The worker’s example on `claude/sleepy-carson-atg0kp` at `a48321052` has 401 pictures at 25 fps.

| Seconds | Frames | What to look at, worst first | Confidence |
| --- | --- | --- | --- |
| 4.32–6.32 | 54–79 | Two trails start beside the bucket as it lifts. At 70 a thin arc rises above the bucket and reaches almost to the far right of the ground. A broad tongue hangs across the cab in this view. At 76 it still links the bucket to the cut. The far strand leaves little visible trace where it ends. | High on shape. The view cannot establish contact with the cab or how much landed. |
| 6.72–8.32 | 84–104 | At 94 a flat strip with smooth sides runs from the teeth to the bed. Scattered lumps sit on its surface. It narrows into strings at the end. The growing mound barely shows individual clumps breaking and rolling down its sides. | High on the strip, moderate on settling behind the sideboard. |
| 12.08–16.00 | 151–200 | A small spill follows the opening gate while the bed is nearly level. Around 169–180 the main load moves behind the gate and rear wheel. At 200 only a smooth pale mound is clear beneath the lip. The viewer loses sight of where most of the bedful went. | High on obstruction. The early trickle is plausible. Neither a missing load nor wheel penetration is proved. |
| 1.12–3.60 | 14–45 | At 14 and 24 a thin arc leaves the mixer mouth above the chute and reaches towards the form. At 24 a second, thicker stream comes off the chute. Later the bucket masks the outlet and the form wall hides the fill level. | High on the two paths. The arc may be a small overshoot. |
| 2.16–4.32 and 14.80–16.00 | 27–54, 185–200 | Coarse dark pieces rise in the scoop. The cut behind it has parallel grooves and a soft rim. The deposited heap becomes as smooth and pale as the surrounding ground. It is hard to recognise the same material after landing. | High on the change of surface. |
| 7.20–11.60 and 14.40–16.00 | 90–145, 180–200 | The bed, chassis and tyres stay at much the same height through impact, departure and braking. The load rides as one mound. No lift cylinder or other support is visible in the open space under the raised bed at 180–200. | A cue missing in this simple model. No force or wheel slip measurement. |
| 16.00 → 0 | 200 → 0 | On repeat the raised body snaps down, the truck jumps back, the heap vanishes and the cut fills in. | Certain on repeat. Fine as a single pass with an explicit end. |

### What works and what can be checked

The ground stays cut after the bucket lifts. Sand is visible in the bed before loading, the crown grows under the pour and travels with the truck. The gate opens before the main slide. Little visible dust suits damp sand. The worker lists dust as absent, so a dry load still needs its own demonstration.

The example starts with **25% in the bed**, an empty bucket and wet sand on the ground. Its loose slope is 38°, slide setting 46°, maximum bed tilt 48° and loose volume factor 1.18 (`blender/carried_example.py`, `core/carried.py` and `core/soil.py` under `fresing_render`). These are example settings. Moisture and packing change real slopes. The gate can release unsupported material before the whole bed slides. This oblique view hides the base of both heaps, so it cannot give a reliable angle. Gravel and dry earth are absent.

The worker reports less than 0.00001 m³ lost in the example. For a visible check, show the same firm-equivalent amount at 0, 54, 76, 104, 145, 180 and after settling. Start with the initial bed plus what left the cut. Account for bucket, bed, material in flight, spill back into the cut or elsewhere, final pile and residue, counting each once. Keep concrete separate. Show the loose outline alongside those figures so swelling and compaction are visible. A second pass with an empty bed would make one bucket easier to follow.

### Round 2, in order

1. **Separate the paths from the way they are drawn.** Compare [Logist Tehnik’s excavator loading sand](https://www.gettyimages.fi/detail/video/closeup-shot-of-excavator-loading-dump-truck-tiedostopankin-materiaali/2050159200). Wet sand can hang together briefly. Excess should detach in clods, follow the motion at release and break on landing. Hold the bucket curled through a slower swing first. Compare the actual airborne pieces with the visible surface at 70, 76 and 94. If pieces really fly that far, check the lip velocity and the amount above the rim before changing gravity.
2. **Remove false connections.** The swing strings, bed sheet and mixer thread share a likely drawing cause. `core/carried.py:1546–1575` groups pieces by source, exit and birth time. `blender/carried_draw.py:483–512` joins successive rows and extends the ends. Split where neighbouring groups have moved apart even if they left close together in time. Keep isolated pieces separate. Give damp sand irregular broken edges. Compare [fresh concrete pouring](https://www.pexels.com/video/concrete-mixer-pouring-fresh-cement-at-construction-site-39924269/). Follow the thicker flow down the chute into the form and show it spreading. If a substantial stream really clears the chute, check the drum outlet and chute alignment separately.
3. **Show the heap forming.** Compare [a tipper unloading pit sand](https://www.pixtastock.com/footage/32529502). Film from the rear quarter and hold until the last clods stop. Show the toe spreading, short slides down the flanks and the truck pulling clear. Carry the grain, damp colour and clumps onto the ground. Show a level side view for the settled slope. Reserve visible dust for dry impact and let it drift after the grains stop.
4. **Give the load weight and finish the shot.** Show the hoist, slight suspension compression as material arrives and recovery as it leaves. Keep the tyres planted. Give the mixer its own unobstructed view. End on the settled pile, then fade before replay. A continuous loop would need to restore the ground and all loads as well as the vehicles.
