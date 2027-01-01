# 1035n · Famous buildings

[See the twelve](../../1035_page/n/README.md) · [Progress](PROGRESS.md) · [References and first twenty differences](REF.md) · [Photo measurements](OUTLINES.md) · [Placement and editing](../../1035/n-API.md)

**Meant to reach** — Twelve recognisable landmarks made from shared pieces, with an ordinary daylight view and one line of advice for the film maker.

**Reached** — Seven monuments and five bridges use small Python recipes at three levels of detail. Real place can replace a matched block or crossing. Pisa leans, the Colosseum has broken rings and the leaves at London and Rotterdam lift with the railings. The film maker keeps the choice.

**Not part of it** — The remaining catalogue, owner signs, logos, light shows and sculptural likenesses. Carved details are simplified. Free placement works in code and still needs the shared controls.

**Next** — Judge the Forth spans and the Roman wall first. They had the largest differences against the photos.

## What the map gets

The existing building outline and bridge switches control replacement. The map keeps its fitted buildings, lower roads and water. An explicit identifier wins over a name. With no identifier the name must match in the right country. A fitted bridge meets the road at both ends. Incomplete spans, strong curves and unrecognised shapes keep the ordinary treatment. A footprint can leave the direction of the front ambiguous. See the [limits and examples of inputs](../../1035/n-API.md).

| Handoff | Work for the lead |
|---|---|
| For the world | Add one landmark picker in Real place and Outdoor from `lm.CATALOGUE`. Show the selected film notice. Save the key, position, turn, positive scale, opening and part edits. Use `lm.build` for placement anywhere and `lm.from_map` for a fitted feature. |

## Shape and finish

* The [reference sheet](REF.md) covers nine countries, more than 30 photos and construction drawings. An independent comparison ranked twenty differences before the build. Two further comparisons led to changes including the Eiffel arch, Arc vaults, exposed pyramid courses, Pisa bells, Forth joints and Sydney pylons. The tower windows, stone carving and the ends of the ruined walls still lack fine detail.
* At all three distances the generated meshes passed the 1% checks for all twelve heights and ten lengths or widths. The [tests](../../../tests/test_landmarks.py) also check selected floor levels, spans, the lean, openings and hinges. These checks cover named measures only.
* [Three overlays per site](OUTLINES.md) compare projected outlines to visible edges picked by hand. The largest sampled offsets were 60.93 m at the Forth, 55.39 m at the Colosseum and 43.87 m at Sydney. Tower Bridge reached 1.86 m. Camera angle, foreshortening and small images limit these estimates. The photo fits do not establish 1% silhouette accuracy.
* The [page](../../1035_page/n/README.md) shows invented settings under the app’s Cycles sky in morning, noon and grey weather. The 2 km camera uses a long lens. The earlier views are plain blocks or existing bridge types for comparison. No ground boundary changed in this part, so there is no new ground edge to measure. Only our drawings and renders are stored here.

## Cost of keeping all twelve together

Run `OPENBLAS_NUM_THREADS=1 python3 tasks/1043/n/cost.py normal` from the root, repeating with `far` and `near`. Each fresh Linux process generates all twelve and retains all the mesh arrays. Times exclude Blender and rendering.

| Detail | Build | Triangles | Arrays | Peak process |
|---|---:|---:|---:|---:|
| Far | 0.552 s | 224,948 | 10.05 MiB | 37.04 MiB |
| Normal | 1.683 s | 1,253,360 | 54.73 MiB | 88.85 MiB |
| Near | 3.078 s | 3,877,432 | 168.06 MiB | 212.25 MiB |

### One square kilometre

The same invented 1035z `whole` scene, once before and once after wiring in replacement, with one identified Arc outline. For reproduction, in a scratch copy of [views.py](../../1035/z/views.py) add `m.area(m.box(-320,-235,45,22), building="yes", wikidata="Q64436", height=49.54)` in the bridge/first/whole block and run `whole <empty-directory> 1000`. Both runs saved and rendered at 640 × 360, three samples, CPU.

| Measurement | Plain | Landmark | Ratio |
|---|---:|---:|---:|
| Make | 50.81 s | 52.61 s | 1.04 |
| Peak make memory | 2,897 MiB | 2,843 MiB | 0.98 |
| Saved scene | 12,499,755 bytes | 12,605,409 bytes | 1.01 |
| Picture | 7.29 s | 7.64 s | 1.05 |

This one comparison was within 1.2×. It preceded the last detail changes. It cannot predict every site or establish a memory saving.

## Verification and limits

* The timed run of `python3 tools/ci_status.py --time tests/test_landmarks.py` passed 22 checks. The time is recorded in the test file. The joined place, nasty maps and bridge placement suites passed another 148 checks. The standard maps include random world checks. Landmark replacement itself was exercised on invented examples.
* The guide built. The gallery has 57 linked JPEGs below 300 kB each. The photo links point to their sources. No third-party model, drawing or photo is bundled.
* Unverified here are live map coverage, split bridge assembly, every possible collision during motion, Windows and GPU performance. The controls above remain with the lead.
* Branch `task/1035n-landmarks` starts at `9f42aee40` on `origin/task/1035z-whole-world`. The early note and references were published on this branch. At the final check of main (`1a0f69da1`), 1041f was still listed as running. All pushes use `[skip ci]`. No full run, queue or merge.
* The brief requested GPT-6.3 Astra at High. This session identifies itself as Codex based on GPT-6. The exact model selection and effort are unavailable here. High was appropriate for the geometry and photo checks.
