# 0993k · Fast boats for 0838d

Second AI · GPT-6 · 29 Dec 2026. Medium requested, actual effort setting unavailable.

**Check the waterline length and drive before using a wake picture.** The [opened brief](../../0838-wake-round-2.md#0838d--the-fast-boat-wake) calls for a 9 m RIB and a 24 m crew boat. The preset crew boat is longer. Its two jets make a poor reference for a single central plume.

| Type | Overall length × beam, draught, waterline length | Mass, cruise / top, nominal turn radius | Source and status |
| --- | --- | --- | --- |
| Outboard RIB | 9 × 3 m, 0.5 m, 7.6 m | 3.3 t, 28 / 38 kn, 36 m | [Opened preset](../../../fresing_render/core/vessel_kinds.py#L138-L142) |
| Twin-hull crew boat | 26 × 10 m, 1.4 m, 24.5 m | 106 t, 22 / 26 kn, 65 m | [Opened preset](../../../fresing_render/core/vessel_kinds.py#L143-L147) |

Radii are estimates from half the preset turning diameter in boat lengths. [Opened basis and vessel links](../../0839/KINDS-API.md#L70-L90). These are simulation inputs. No sea trial is implied.

## What the simulation actually produces

**Do not scale the central tail by the whole catamaran beam.** Applying the [opened prototype](../../0597/wake/wake2.py#L666-L688) directly to the [crew preset](../../../fresing_render/core/vessel_kinds.py#L143-L147) at 25 kn gives a crest 1.64 m above still water, 32.58 m astern. Substituting half a single hull's width (1.3 m instead of 4.9 m) gives 0.44 m at 8.64 m. Both are sensitivity estimates. Neither establishes the actual jet tracks or where they merge.

I sampled the prototype down the centreline every millimetre to 100 m astern. Use speed through water, [waterline length and half beam](../../0597/wake/results/renders_final.json#L347-L354), [half-angle of the dominant waves](../../0597/wake/wake2.py#L515-L520) and [trim scale](../../0597/wake/fast.py#L30-L56). Height is relative to undisturbed water. All numeric rows are **estimates from that simulation**. The angle runs from the centreline to one arm, independent of the spray fan.

| RIB speed (kn) | Half-angle | Bow up | Hollow minimum (m) | Tail peak (m) / distance aft (m) | Basis |
| --- | --- | --- | --- | --- | --- |
| 10 | 19.47° | 0° | 0 | absent | [Estimate](../../0597/wake/wake2.py#L666-L688) |
| 15 | 13.42° | 3.10° | −0.19 | 0.35 / 6.18 | [Estimate](../../0597/wake/wake2.py#L666-L688) |
| 20 | 10.07° | 4.50° | −0.27 | 0.50 / 7.48 | [Estimate, opened render log agrees on angle](../../0597/wake/results/renders_final.json#L347-L354) |
| 25 | 8.05° | 4.50° | −0.27 | 0.50 / 8.78 | [Estimate, opened trial log agrees on angle](../../0597/wake/results/renders_trial.json#L207-L214) |
| 30 | 6.71° | 4.50° | −0.27 | 0.50 / 10.08 | [Estimate](../../0597/wake/wake2.py#L666-L688) |
| 45 | 4.47° | 4.50° | −0.27 | 0.50 / 13.98 | [Estimate beyond preset speed](../../0597/wake/wake2.py#L666-L688) |

The fixed trim and crest height at higher speeds come from the blend reaching its limit. The [opened study](../../0597/wake/NOTES.md#L103-L107) chose them visually. The [mesh record](../../0597/wake/results/fast_mesh.json) gives a hollow length of 7 m at Froude 1.42, consistent with the faster trial. Using it for the slower final picture would move the peak too far aft.

| Waterline used | Half-angle at 10 / 20 / 25 / 30 / 45 kn | Evidence |
| --- | --- | --- |
| 23 m, proxy for the requested 24 m boat | 19.47° / 16.69° / 13.35° / 11.12° / 7.42° | [Estimate using study length](../../0597/wake/NOTES.md#L85-L87) |
| 24.5 m, crew preset | 19.47° / 17.22° / 13.78° / 11.48° / 7.65° | [Estimate](../../../fresing_render/core/vessel_kinds.py#L143-L147) |
| 30 m, upper waterline example | 19.47° / 19.06° / 15.25° / 12.70° / 8.47° | [Estimate from angle formula](../../0597/wake/wake2.py#L515-L520) |

## View checks

[Viewing distances from the brief](../../0992-more-for-the-second-ai.md#0993--sources-and-sizes-for-what-is-built-next), estimated visibility.

| Boat | 2 m | 5 m | 30 m |
| --- | --- | --- | --- |
| RIB | Wet chine, spray root, immersed drive legs | Spray sheet breaking into drops, transom hollow | Side trim, V and fading centre streak |
| Crew | Jet exits, wet inner hull faces | Separate wakes, tunnel spray | Outer arms, bow fans, where the trails meet |

Opened renders only. [Wide aft quarter at 20 kn](../../0597/wake/img/round2_fast_day.jpg) shows both arms. [Aft quarter at 25 kn](../../0597/wake/trials/fast_rib_quarter_round2_b.jpg) shows the outboards and exposed underside. [Wide view from the same side](../../0597/wake/trials/fast_rib_wide_round2_b.jpg) shows separation farther aft. [Close stern](../../0597/wake/trials/fast_rib_close_round2_mesh.jpg) shows the water at the legs. [Trial key](../../0597/wake/NOTES.md#L76-L77). No airborne drops to measure here.

## Missing evidence

No real speed-matched photographs, trim, wake profiles, spray reach or rooster heights verified for either hull. External research access was restricted. [Aerial wake observations](https://doi.org/10.1103/PhysRevLett.110.214503) and [wake-angle analysis](https://arxiv.org/abs/1406.0422) are leads from the opened study, unchecked here. Aerial arm angles alone cannot establish running trim or spray height. Medium was adequate for reproducing the simulation.

| Follow-up | Files | Size |
| --- | --- | --- |
| Add measured runs with displacement, drive, depth and speed through water, plus scaled broadside and stern photos | This sheet | Medium |
| Compare separate jet trails with the single central crest at matching load and speed | This sheet and 0838d review | Small |
