# 0993g – Water beside wheels and hulls

**The spray count alone would pass a poor-looking ford.** In [the opened prototype results][ford] the fastest wheel in shallow water makes only about 1.2% more drops than in the deepest run. Yet the bow rise differs sixfold. Measure the fan's reach and height separately from the connected sheet of water.

## Wheel in still water

[Opened raw runs][ford] for a [0.36 m wide wheel](../../0796-study-water-round-moving-things.md#L124-L125). Each cell gives bow rise above still water in cm / drop count in the simulation. These are software results. The counts have no physical droplet size or collection interval attached.

| [Depth and speed][ford] | 1.5 m/s | 3 m/s | 6 m/s |
|---|---:|---:|---:|
| 10 cm | 15.1 / 0 | 30.5 / 1324 | 8.0 / 5763 |
| 30 cm | 20.6 / 40 | 40.4 / 918 | 38.7 / 5718 |
| 60 cm | 29.6 / 289 | 47.3 / 559 | 48.2 / 5694 |

[At 30 cm depth and 1.5 m/s][ford] the stored hollow is −34.4 cm. That would be below a flat bed if read as a free surface. Check the bed and wet mask at the measuring point before using any minimum. Film the side against a scale for the crest and the front for the lateral fan. Keep wheel radius, width, tread, slip and speed relative to water with each run.

[ford]: ../../0796/results.json#L78-L160

## Spray measured here

[Opened wheel and channel helpers][setup], [solver][solver], CPU at fff8d8696. Simulation estimates throughout. In each cell read **live points / lateral reach / height**, both distances in metres. Take the separate 95th percentiles of absolute distance from the wheel centre plane and elevation above still water. A dash means no sample.

| [Still depth and travel speed][brief] | 1.5 m/s | 3 m/s | 6 m/s |
|---|---:|---:|---:|
| 10 cm | 0 / – / – | 312 / 0.52 / 0.29 | 3396 / 1.58 / 0.98 |
| 30 cm | 0 / – / – | 63 / 0.31 / 0.29 | 5630 / 1.24 / 1.00 |
| 60 cm | 0 / – / – | 62 / 0.40 / 0.41 | 4661 / 1.40 / 1.02 |

[Repeat][setup] with a disc of radius 0.40 m and width 0.36 m, axle along y, rolling without slip along x from (2, 2) m, centre one radius above bed. Flat open patch 12 × 4 m, 5 cm cells, zero roughness, defaults otherwise. Read [picture spray][solver] after 32 frames at 24 fps. One instant only. The patch can lose drops at its sides and [caps live points at 6000](../../../fresing_render/core/moving_water.py#L914-L917). The shallow fast run gives the widest fan here, while the middle depth has most points. Do not equate either to thrown mass.

## Box hull towed in a closed channel

[Opened box helper][setup] and [hull brief][brief]. My CPU simulation estimates below use a 1 × 0.5 m box drawing 0.10 m, top 1 m above still water. No rotation or heave. Read each cell as **bow rise / signed surface change beside midships / water thickness under the centre**, in mm. Positive means up. The last column of each triple is a solver cell value under an obstacle.

| [Speed through initially still water][brief] | 1 m/s | 2 m/s | 3 m/s |
|---|---:|---:|---:|
| 0.20 m deep | 31 / −19 / 81 | 65 / +38 / 139 | 21 / +45 / 176 |
| 0.50 m deep | 11 / −5 / 428 | 42 / −11 / 413 | 42 / +49 / 482 |
| [Speed head U²/(2g)][brief], mm | 51 | 204 | 459 |

[Repeat][setup] in 16 × 4 m closed water, 10 cm cells, zero roughness, waves on, spray off. Start at (4, 2) m. Move along x at 24 fps. Average frames 61–72. Round centre to nearest grid corner. Take peak [drawn height][solver] 0.1–0.5 m ahead of bow within 0.2 m of axis. Average both sides at 0.4 m off axis within 0.1 m fore and aft. Average **h** on the central two rows and three columns starting one column before the rounded centre.

**Check the grid first.** [At the shallowest, slowest setting][setup], using the same physical central square of side 0.2 m on both grids, halving cell width from 10 to 5 cm gave bow 31 → 31 mm, side −19 → −24 mm and underbody thickness 77 → 59 mm. Mean longitudinal water speed there changed from −0.30 to −0.38 m/s in the bank frame. The bow agrees much better than the underbody flow. These short runs include start-up and possible reflections. No steady canal law follows from them. Keep hull squat separate. [The solver raises the effective bed](../../0862/WATER-API.md#L131-L135) and the film holds draught fixed.

## Wake angle and wash at a quay

| [Opened prototype runs](../../0796/results.json#L21-L40) | Measured half-angle | Theory estimate |
|---|---:|---:|
| Length 2 m, depth 4 m, speed 2 m/s | 22.4° | 19.47° |
| Length 1 m, depth 0.3 m, speed 3 m/s | 37.9° | 34.9° |
| Same shallow tow at 4.5 m/s | 24.4° | 22.4° |

Measure from the track to one arm. [Later tests](../../../tests/test_moving_water.py#L185-L218) fit shallow peaks and a deep outer contour differently. The [later solver](../../0862/WATER-API.md#L119-L121) reports 33.5° shallow and 19.7° deep. For supercritical shallow flow use asin(√(gh)/U). Deep water's outer wedge and the brightest waves differ. [Opened wake notes, search-derived](../../0597/wake/NOTES.md#L81-L88) estimate 13.3° for the strongest waves of a 23 m boat at 25 kn. [Paper](https://doi.org/10.1103/PhysRevLett.110.214503) and [follow-up](https://arxiv.org/abs/1406.0422) were inaccessible.

**A quay should interrupt the wash.** [Opened jet function](../../../fresing_render/core/vessel_work.py#L358-L368) at full load and zero knots gives a 20 m decay length. At [1 m gap][brief] the centre still has an estimated 95% foam signal and the half-width reaches 1.8 m. This function has no wall input. Check for foam behind the wall, sideways spreading at impact and duplicate churn. [Opened wall test](../../0862/WATER-API.md#L131-L132) reports 88% leakage for a 10 cm plate on 10 cm cells. No measured jet velocity, return flow or wall run-up was available.

**Views** ([opened renders](../../0796/img/hull.jpg) from above the side and [oblique wheel view](../../0796/img/poster_clip_wheels.jpg)). Estimated checks at 30 m are wake opening and fan width, at 5 m the bow ridge, tyre hollow and wall reflection, at 2 m the tread exit, wet band and separate drops.

**Missing evidence.** Public papers were outside the available network access. No towing-tank or canal plots digitised, experimental tyre distributions, measured hull mass, real photos or validated wash dimensions. [The earlier study](../../0796-study-water-round-moving-things.md#L71-L72) points to [quay wash](https://repository.tudelft.nl/record/uuid:a3768fea-74e0-42e7-b2c4-b4c5a85ea98e), [fording](https://saemobilus.sae.org/content/2021-01-0205) and [spray](https://vtechworks.lib.vt.edu/bitstream/10919/50471/1/SURF2012_0090.pdf). Treat those as leads only.

Second AI · GPT-6 · 29 Dec 2026. Brief requested GPT-6.3 Astra · High. Actual picker and effort unavailable. High suits the grid and sampling checks.

[setup]: https://github.com/Fresing-nl/CAD-render-animation/blob/fff8d86963f27de5654e40f8620973029857d170/tests/test_moving_water.py#L18-L59
[solver]: https://github.com/Fresing-nl/CAD-render-animation/blob/fff8d86963f27de5654e40f8620973029857d170/fresing_render/core/moving_water.py#L745-L768
[brief]: ../../0862-water-that-moves.md#L203-L228
