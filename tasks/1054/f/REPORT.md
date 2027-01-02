# 1054f – Pictures and films render quicker

## Result for the lead

In a film of the test machine with a solid background, moving the camera used to make Cycles copy the mesh **50 times in 50 frames**. It now copies it **once**. The first run took **18.075 → 11.239 seconds** (38% less). This is a small, deliberately cheap CPU render. The copy count is the repeatable result. The timings vary with load.

A warm-up and four more 50-frame runs with one Cycles render thread gave new 46.84 s, old 50.83 s, old 36.96 s and new 25.24 s. The two means are **43.89 → 36.04 s (18% less)**. CPU process time actually averaged 18.92 → 21.60 s, so the first elapsed-time saving of a third is **not reliably established**. Sampling still dominates the small scene. The repeated files matched byte for byte across all four runs. In every case the old path made 50 copies and the new one made one.

![4K timing picture and enlarged frame 50, before left and after right](studio-pair.jpg)

A still has no previous frame to reuse. Across four alternating pairs on a 3840 × 2160 colour and opacity ramp, the background step alone fell from a median 1.83 s to 1.19 s. Each file was identical (1,587,791 bytes). There is no demonstrated general speed-up for whole 4K stills. The wind park has a moving sea and a moving vessel, and uses the sea as the background. It never uses the changed colour operation. Its film took 276 → 377 s and the mesh was copied on every frame in both runs. The earlier and later wind runs are a control for the background change, made before the separate Close-up optimisation.

The 1054b coast film took **361.543 → 332.801 s** (8% less elapsed time). The scene stage alone still took 5.18 seconds per frame. The camera looks inland but the project has a live sea, camera-dependent plants, ground and lights. The background is SEA here too. The large change in still time includes a drop in sampling, which this patch cannot explain. Do not extrapolate it to another machine.

![Truck and its shadow, old and new](coast-pair.jpg)

## Where the time went

Linux cloud machine, AMD EPYC 9V74, four CPUs of quota, 16 GiB limit, Blender 5.2.3 via bpy, Cycles CPU. These are elapsed times on a shared machine with concurrent tasks and variable CPU availability. A single 4K run in each direction and 50 film frames in each direction per project. They are stand-ins for the owner's Ryzen 9 9900X and RTX 3090. The order and changing load affect the numbers, especially the first picture, setup and sampling. The unchanged wind park illustrates how large this can be.

Each stage and **mean** is in milliseconds per picture. **Run** is seconds for the whole still or all 50 frames. Copies and syncs are counts for the whole run. The gap averages the 49 intervals. The total counts each interval once. A zero under noise means noise removal was switched off for this timing pair.

| Public project | Prepare | Update | Scene | Sample | Noise | Finish | Write | Gap | Mean | Run (s) | Copies | Syncs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| studio still before | 1483.96 | 1.92 | 3876.53 | 46055.23 | 0.00 | 4011.49 | 8864.77 | 0.00 | 64293.90 | 64.294 | 1 | 11 |
| studio still after | 74.59 | 7.72 | 1832.60 | 54439.89 | 0.00 | 6439.11 | 14596.57 | 0.00 | 77390.49 | 77.390 | 1 | 12 |
| studio film before | 0.66 | 18.87 | 89.49 | 185.68 | 0.00 | 29.87 | 36.79 | 0.14 | 361.50 | 18.075 | 50 | 581 |
| studio film after | 0.43 | 4.05 | 122.59 | 79.70 | 0.00 | 9.64 | 8.33 | 0.06 | 224.79 | 11.239 | 1 | 12 |
| wind park still before | 1301.30 | 1292.49 | 3640.41 | 240770.47 | 0.00 | 8858.94 | 100475.42 | 0.00 | 356339.03 | 356.339 | 1 | 969 |
| wind park still after | 3554.99 | 1640.16 | 8427.85 | 280613.95 | 0.00 | 16129.80 | 110880.59 | 0.00 | 421247.33 | 421.247 | 1 | 952 |
| wind park film before | 0.41 | 613.65 | 3768.64 | 545.37 | 0.00 | 346.07 | 247.07 | 0.22 | 5521.42 | 276.071 | 50 | 47754 |
| wind park film after | 3.44 | 921.97 | 5062.30 | 650.19 | 0.00 | 507.47 | 392.43 | 1.44 | 7539.20 | 376.960 | 50 | 48239 |
| coast still before | 64198.01 | 10658.14 | 18478.62 | 58249.63 | 0.00 | 2535.86 | 8068.83 | 0.00 | 162189.09 | 162.189 | 1 | 3365 |
| coast still after | 13264.19 | 2958.26 | 8654.10 | 37538.64 | 0.00 | 1433.31 | 4056.78 | 0.00 | 67905.26 | 67.905 | 1 | 3466 |
| coast film before | 0.92 | 1467.79 | 5574.92 | 86.79 | 0.00 | 71.26 | 29.12 | 0.06 | 7230.85 | 361.543 | 50 | 2790 |
| coast film after | 0.34 | 1309.79 | 5177.63 | 84.51 | 0.00 | 62.62 | 20.99 | 0.14 | 6656.03 | 332.801 | 50 | 2787 |

- **Prepare** starts at our call, including still setup or camera move and space check. **Update** covers Blender's frame changes and dependency updates between callbacks. **Scene** covers the rest up to Cycles' first sample, including sync, building acceleration structures, transfer and any remaining update. These are consecutive wall-clock intervals. Blender does not expose a pure transfer timer here.
- **Sample** ends at Finished. **Noise** uses Denoising to Finishing when Blender reports both. For small pictures Cycles can include it in sampling. In a separate tiled 4K studio test, one sample with noise removal took 423.5 s from render call through finish. **340.1 s** of that was CPU OpenImageDenoise alone.
- **Write** includes tiled buffer readback, Blender's final processing, conversion and saving through render_post. **Finish** includes our file checks, solid colour, any labels and final placement. The public frames had no extra labels. **Gap** is the interval left between calls, including the loop and timing hooks. The test stops at finished PNGs and excludes film editing and encoding.
- On the owner's PC our preparation, dependency graph, scene synchronisation work on the host, background colour, file validation, compression and disk work still use the CPU. Device transfer and acceleration structures can involve both. Sampling moves to the graphics card. The app requests GPU noise removal on GPU jobs when available. The CPU noise time above cannot predict the RTX time.

## What changed between pictures

The film already kept Cycles data. The old background operation loaded a temporary Blender Image and created a second Image, then removed them. This invalidated the render graph. Alternating the operation on frames 2, 4 and 6 gave mesh copies on 1, 3, 5 and 7. The same camera move without that operation kept the mesh.

PNG now goes through Blender's separate image buffers in `blender/render.py`. A single 192 KiB table holds the exact old float32 result for every channel and opacity pair for the most recent background colour. No project, image, camera or window reference survives. JPEG and other unsupported inputs retain the Image path. A three-frame queue test failed with copies 1/1/1 and now gives **1/0/1** for first frame, camera move and a real mesh edit.

Copies count Cycles' “Copying Mesh to device” notifications. Syncs count “Synchronizing object” messages, which Blender can coalesce. They do not measure bytes or distinct objects. No names or callback text are recorded by the check. In the studio all 12 new sync messages came on the first frame. In the wind park every frame requested a mesh copy. Animation and water still need frame updates. No blanket bypass of handlers, lamps or ground updates was added. The queue sets up the world and lamps once per film, and Close-up plans by shot. The timing loop exercises the frame writer directly, without a separate animation Build or a multi-shot plan.

### Why the coast still updates

After the timed sequence I started a fresh render graph at frame 50. It reported 3,243 syncs. Moving only the camera 4 cm at frame 50 reported 58, advancing to 51 without moving the camera reported 48, and another 4 cm move at 51 reported 54. Each had one mesh-copy stage. In the 50-frame measurements the first film frame could reuse the still’s graph in the saved coast project. On this scene one mesh notification does **not** mean all 3,601 objects were sent again.

The dependency graph marked ground pieces, trees, bushes, grass, sea, the truck and lights. Twelve spotlights reported shading updates. The ground and plant Geometry Nodes read the active camera to choose tiles, thin grass, and preserve a 30 m ring for shadows and reflections. The lamp distance drivers use the moving camera through FR lamp eye (`blender/lamps.py`). The sea has time drivers (`blender/surroundings.py`). Freezing the first frame's choices would risk missing a newly visible plant or changing light and water. This remains a cost. A useful next measurement is the same camera path with each of these layers isolated in a disposable copy.

## What can safely be skipped

In `core/close_up.py` a box completely outside a camera plane no longer needs 28 detailed point projections in a crowd. The same inverse is used for the middle ray and nearest point. The existing 6% margin, shifted and parallel lenses, singular transforms and middle-ray hits stay. The independent tester found a 32-bit projection just inside the margin which rounded outward. The regression test failed before converting the plane calculation to double precision and passed afterwards.

With 12,000 boxes (seed 1054, mixed transforms including singular ones, four alternating trials), the medians for this decision alone were **1.649 → 0.527 s** in perspective, **1.012 → 0.417 s** in parallel and **0.847 → 0.182 s** with a shifted lens. Both returned arrays matched exactly in all three views. These are preparation measurements, separate from the film frame times.

The app already draws interiors of the generated houses in a window shader (`blender/building_looks.py`), limits distant plants outside the camera while keeping a nearby ring (`maker_scatter.py`) and selects nearby ground detail (`ground_pieces.py`). Automatic Close-up already requires a projected length of 100 pixels. A subpixel part cannot get that extra detail. **Ordinary meshes can still be sent**. A hidden part can shadow a visible one or appear in glass or water. The new rejection removes work from choosing detail. It does not delete ordinary geometry, disable rays or promise zero transfers for every object behind a wall.

## What the choices look like

From left to right in each strip, the first is **16 samples, 12 maximum bounces, threshold 0.01, noise removal on**. The next four change one setting each to **4 samples**, **2 maximum bounces**, **threshold 0.2**, and **noise removal off**. Adaptive minimum 4, fixed view, 256 × 144. Seconds in the sampling interval include any inline noise removal and exclude initial scene setup. These small tests show choices. The app keeps the existing presets.

**Studio** — 11.25 / 8.57 / 14.06 / 8.50 / 7.36 s. The small pins and the white ball are useful checks. With noise removal off the floor shadow and the plate are grainy.

![Studio variants](studio-choices.jpg)

**Wind farm** — 25.04 / 8.85 / 25.86 / 22.26 / 18.61 s. Four samples soften the wake and the water. Without noise removal the deck is visibly noisy. Keep the higher sample option for reflections.

![Wind farm variants](wind-choices.jpg)

**Coast** — 2.88 / 0.89 / 1.98 / 1.87 / 1.50 s. Compare the front wheel, the mirror and the line of trees. Noise removal visibly smooths the hillside. In this small view the two-bounce variant looks close, but this test cannot establish equivalence for glazing or interior reflections.

![Truck variants](coast-choices.jpg)

## Repeat the check

- Use Blender's Python environment with the repository dependencies. Run `python tests/demo_made.py /tmp/wind` to build the public demo. Run `python tools/measure_render.py studio /tmp/studio-new`, `python tools/measure_render.py demo /tmp/wind-new --demo /tmp/wind` and `python tools/measure_render.py coast /tmp/coast-new`. Give each run a fresh directory. Add `--old` for the Image comparison or `--choices` for the strip. The tool writes per-frame JSON and PNGs. For the original box test use `fresing_render/core/close_up.py` from base `3272e3df3` in a separate checkout. The old switch alone isolates the background change.
- Here each pair reopened the same saved project. Studio uses the draft test machine and Product lighting. The wind park uses the public draft demo. Coast uses 1054b's public place script, the frame 2 truck view with camera keys removed and Sun lighting, an invented 1 km square, 33-part car, 108 light copies and a full truck. The reusable check builds the same layout from the bundled invented map. The camera steps along X by 0.001, 0.3 and 0.04 m respectively in the CPU tests, subject to the demo's own animation.
- The paired CPU work uses 3840 × 2160 stills and **160 × 90** frames, one sample without noise removal to expose the cost of the scene and PNG steps. The small frame size deliberately limits CPU cost. This is a timing override on the public examples. Full PC check → **Where render time goes on the coast** (`render.coast`) runs **one 4K still and ten 960 × 540 frames**, eight samples, noise removal enabled, 0.1 m steps, on the graphics card. It reports the same intervals and counts. Here the no-GPU path correctly skipped the row. The RTX 3090 measurement remains open.

## Verification and handoff

- The 4K studio picture and its 50 frames matched byte for byte. All 51 wind park outputs matched by decoded pixel signature including dimensions and depth. The wind files have different render times in their metadata. All 51 coast outputs also matched by pixel signature. The independent tester checked both 4K pairs at 16-bit precision.
- Every byte value paired with every opacity matched the old Image output for three backgrounds. The independent tester also compared 32 colour and size cases including JPEG and Unicode paths, reset projects twice, checked undo and redo with no leftover Image IDs and interleaved two scenes with Client view locked. Background Blender exposed only one window. Two live windows remain unverified.
- The tester inspected the public before and after pictures side by side, including studio frames 1/25/50 and wind frames 1/5/10. The tester also inspected coast frames 1/3/5 and both 16-bit 4K pairs for the truck and the ship. Mirrors, wheel details, railings, shadows and water reflections matched. The low sample count limits fine judgements on the small frames.
- **141 local tests passed**. Render speed, PC check and Close-up queue 51, Close-up maths 23, queue 14, Close-up in Blender 31, picture file 12, output formats 10. Run Blender groups in fresh processes. An initial combined run hit duplicate add-on registration in the queue fixture. Its separate run passed. Two EEVEE tests skipped without a display and both passed on rerun with surfaceless EGL and Mesa software rendering. Guide built, version stamp check and whitespace check passed.
- The environment allows Git over HTTPS for the selected repository. GitHub Actions API access is unavailable, so the lead must confirm the full run for code commit [a01b15cd7](https://github.com/Fresing-nl/CAD-render-animation/commit/a01b15cd79f949debc571b77300846ec121e16b5) in [Actions](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1054f-quicker-render) before integration. The remote branch pointed at that exact commit 37 seconds after the push.

Design and implementation by the builder. The independent tester ran scratch comparisons and reported the projection issue. No agent changes were merged. Assignment in the brief was GPT-6.3 Astra · High. The runtime identifies itself as Codex based on GPT-6 and does not expose the exact picker variant or effort. High was appropriate for the geometry and colour comparisons.

Branch `task/1054f-quicker-render` started at `3272e3df3` on `origin/task/1041f-world-3` because that work was outside main when this task began. No queue or merge. No release number or preset changes.
