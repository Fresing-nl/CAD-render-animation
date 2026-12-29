# 1001b · Crawler piling rig

[STEP](rig.step) · [CadQuery script](rig.py) · [Left](left.jpg) · [Right](right.jpg) · [Front and details](front.jpg) · [Back and details](back.jpg) · [Top](top.jpg) · [Bottom](bottom.jpg)

The upright model has **217 named parts in 31 assembly nodes**, counting the root. Some parts contain several solids, such as a row of bolts. CadQuery reopened **921 valid solids** with positive volumes, 921 closed shells, zero open shells and 12 colours including translucent glazing. The STEP is 14,444,313 bytes. The six pictures were rendered in Blender from the reopened STEP. The elevations turn slightly to show depth.

## Two rounds on 29 December 2026, UTC

| Round | Start | End | Result |
| --- | --- | --- | --- |
| Build and compare | 21:39:51 | 21:44:09 | 170 parts, 719 solids, 13,584,258 bytes |
| One revision and final checks | 21:44:20 | 21:47:39 | 217 parts, 921 solids, 14,444,313 bytes |

I opened all three distinct Commons photos behind the [ten comparisons](../../0992/b/REVIEW-2nd.md#piling-rig--pile_whole-near--another-round). All were accessible. I compared the first six views with them. The long pile, triangular stays, open hammer casing and hanging loops read well. The jib looked flat, the sides of the leader too smooth and the hammer foot too light. I steepened the jib, wrapped the ropes around the three sheaves, added guide webs, slotted shoes, rungs and a ribbed collar, and detailed the cab, winch supports and engine deck. The pile sits in the helmet and lower jaws with its toe on the ground. It is not hanging free.

The first check missed colours that CadQuery put on the solids of a compound. The script now checks those too. Spline hoses made up about 575,000 of 934,190 triangles in the first render. Straight runs with tangent bends brought the whole model to 544,822 triangles at the same render settings. Fresing Render may tessellate it differently. No app import or CI run here. The comparison in 1001c covers the app.

## Measurements from the final STEP

The [reference table](../../0891/REF-machines.md) supplies the targets. Coordinates and lengths below are in millimetres. X points forward, Y left, Z up.

| Target | Result |
| --- | --- |
| 3,490 road width | 3,490 across track shoes, difference 0. The upright assembly stays within this width. |
| 3,400 road height | 3,400 to the cab beacon on the carrier, difference 0 for the carrier alone. A folded road configuration was not built or measured. |
| 19,500 mast height | 19,500 to the tip sheave, difference 0. Both tracks and pile start at Z = 0. Overall length 10,619. |
| 18° lean in any direction | Exported at 0°. At 18° from vertical, sampling azimuth every degree gives 6,968–9,078 between each stay's pins. This checks required length only. Full travel, clearances and stability are unproved. |
| 6 t drop | The 620 diameter × 2,532 ram alone gives 6.001 t at an assumed 7,850 kg/m³, about 1 kg over. The lifting rod is separate. |
| 71.9 t working, 49.3 t travelling without hammer, 9.6 t hammer | Size references only. The covers, pin joints and internal equipment are simplified solids. Their masses and the differences from these targets are unknown. |

All other dimensions, colours and connections are estimates from the photos or design choices. These include the 740 shoes, 465 square × 10,500 concrete pile, 5,780 overall hammer height including socket, 950 drop stroke, six pump hoses, four hanging returns and the pivot locations. This is a visual model. Pins, tubes and covers can overlap at connections.

## Setting up motion in 1001c

The STEP carries separate groups in one pose. Set pivots on the geometry after import. A plus Y coordinate below is the left side, minus Y the right.

| Group | Axis or pins in the upright pose |
| --- | --- |
| Upper carriage | Z through (0, 0, 1160). Both track groups stay under Undercarriage. Each track moves as a unit. |
| Raise yoke | Y through (1000, 0, 1770). Each raise barrel starts at (1750, ±160, 1520), rod ends at (3420, ±160, 2870). |
| Tilt cradle and Leader | Pitch around Y and roll around X at (3890, 0, 3250). Each lean barrel starts at (−440, ±660, 2680), rod ends at (3950, ±480, 9500). Aim each half at the opposite pin. |
| Sliding hammer | Along leader Z. All three shoes had 9 mm minimum rail clearance at offsets 0, −4500 and −8000. |
| Drop weight | Along hammer Z. Lift 950 and drop to 0. Ram intersection with the casing was zero at 0, 475 and 950. |
| Winch drum and Cab door | Drum about Y through (0, 0, 2100). Door about Z through (550, 1675, 0), positive to open. |

The pile is a separate root part centred at (5490, 0). Move it down with the hammer for driving, or align it to the leader for a leaning shot. Re-route the fixed hose and rope solids for another pose, including the main fall in Crown. They do not stretch with the cylinders or follow the drum automatically.

## A second size

Run `python3 rig.py` with CadQuery 2.7.0 to regenerate and check the file beside the script. Back up the STEP first to keep both sizes. Changing HEIGHT moves the head and adjusts the spine, guides, risers and ropes. SEAT sets the pile length and hammer position. WIDTH and SHOE set track spacing and shoe width. A larger carrier or hammer needs edits to the deck, yoke, cylinders, sockets, hose routes and their clearance checks. STROKE checks available space only.

The brief assigned GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose the picker suffix or effort setting. High was appropriate for the geometry and STEP checks. No subagents ran.
