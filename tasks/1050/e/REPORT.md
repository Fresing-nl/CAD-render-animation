# 1050e – The joined app measured

In progress. The figures come from the public test machine and the invented farmland map only.

## Repeating the comparison

Use the Linux test venv with Blender 5.2.3. Give the checkouts in the order to run them, each with its own tests and tools. Choose a new output file.

```sh
~/venv/bin/python tools/ci_stress.py --measure readings.jsonl ../before ../joined .
```

Ten turns per size and setting. Each turn starts a fresh process for each checkout in order. The first checkout makes the shared fixtures once. Each completed picture adds one JSON line with the commit, run, conditions, wall seconds, project bytes and peak resident MiB. For a smoke test add `--small --runs 1`. The usual PC check command stays as it was.

**Machine.** Linux, Intel Xeon Platinum 8573C, four CPU quota, 16 GiB, local storage, CPU Cycles. The test measures Blender through bpy. It cannot predict Windows startup, drawing pixels in the viewport or RTX performance. Other work including tests overlapped part of the run. Medians reduce spikes but small changes need a second check.

**Model.** The frame from `tests/data/test_machine.step`, repeated as separate parts with unique names in groups of 100. One shared mesh. Ten rotating joints. The same saved Real place from `farmland.json`, 1,000 m square, 2 m grid, grass off, or no place. Import starts at the STEP cache and includes creating the objects and Structure list. It excludes reading and meshing the source and generating the place. Save writes an uncompressed project without a thumbnail. Open reads it back.

**What the clock covers.** Start runs from importing bpy through app registration with an empty project. Tab runs the operator from Import to Structure. Click picks P000111 after the face is known, including selection and view update before idle preparation. Panel runs the Structure draw callback with a test layout. Search asks for P000111 and checks that three rows appear. Build bakes the ten moves. Play averages frames 2–6. Picture writes frame 7, 160 × 90, one sample, no denoising. Memory is the process high-water mark, including setup.

## What changed

The baseline is `76d074917` (0.2.750). The join is `a77a7f9c6` from `origin/lead/join-c`, still labelled 0.2.758. This was the specified fallback while main was on 0.2.758. It includes seven tasks. It excludes the separate 1041f world work. The first repairs are at `97b4cbcbb`. The farm search follow-up is `0a92254b8`, the import change `8a70bf9bb`.

### A farm in an older project

The join took more than twice as long to save and reopen the small model on the farm. Worse, the reopened farm had **no faces on five hedges and two gardens**. For a direct check, open the 0.2.750 farm in each build and look at the meshes in the extra pieces collection. [Counts for all seven](farm.jpg).

I traced this to `f3b5d08f5` (1015f, in the 1041a join). The new barrier builder made leaves. The older project had just one foliage material. During refill, where new materials must not be added, the mesh writer declined the result. The empty mesh triggered the same expensive work a second time. In a separate profile of opening the 3,000-part farm, the hedge builder ran 16 times and took 15.2 seconds including its callees. It took another 9.3 seconds during save. Profiling adds overhead.

The fix uses the earlier sweep, including gaps, gate posts and garden edges, when refilling a hedge that carries the original look. The existing material slots, counts and hashes of the vertex coordinates matched 0.2.750 on the seven pieces and the bridge. New hedges and explicit edits still use the current builder. The regression test saves, opens and then changes a hedge. It failed before the fix.

### Three frequent actions in Structure

- **Picking a part.** Building the selection tree read the kind twice per ordinary object. It now reads it once. The measurement includes the view update and the first lookup of the rows, so a change in that work need not produce a proportional change in the whole click.
- **Drawing Structure.** Keep the parent indices from a rebuild or from indexing the rows. The draw still asks which branches are open each time.
- **Finding a part.** In `f6faaebcd` (1006f) reading a whole column of parents helped broad searches but charged the same cost for one hit. Keep the lower-case labels with the parents and reuse both. A different scene, load, undo or changed tree invalidates the snapshot. No Blender row is kept alive.

The farm revealed a second problem with my first change. Its first view update advanced the counter used for movement and discarded the labels. I followed the key across pick and view update on the same saved 3,000-part model. It went from generation 2 to 3 with all 3,031 Structure rows unchanged. The cache now uses the row revision and explicitly clears on load, undo and redo. The search in that profile fell from 3,045 function calls to 10. A test forces the counter change and then simulates undo with a different label and the same row count.

### Import

At 25,000 on the farm the join took 21% longer to import. This did not repeat without a place. A separate profile split placing objects, updating the view and building Structure. The importer placed 25,251 objects, flattened 50,502 identical-in-pairs matrices and converted the frame colour 25,000 times in both builds. Those counts predate the join. The view update also varied by seconds. I could not isolate a commit for the entire 21%.

The importer now flattens each actual Blender placement once and gives CAD and rest independent copies. It remembers repeated RGB values for just that import. On the same data I counted 25,251 matrix conversions and one colour conversion, with the same object count. The test on the unmodified public machine caught 26 conversions for 13 nodes and checks that writing one pose leaves the other alone.

### What starts with an empty project

| Measurement | 0.2.750 | Joined | Mended |
| --- | ---: | ---: | ---: |
| App modules after registration | 1,658 | 2,165 | 2,164 |
| Source bytes in the registration cache | 19,981,089 | 22,057,575 | 22,060,265 |
| Extension ZIP bytes | 91,573,411 | 98,765,940 | 98,768,876 |
| Guide, compressed bytes | 24,828,841 | 27,520,557 | 27,520,903 |
| Core, compressed bytes | 7,825,616 | 10,264,593 | 10,266,178 |
| Blender code, compressed bytes | 6,553,221 | 7,255,549 | 7,256,554 |
| Data, compressed bytes | 49,732,558 | 50,954,646 | 50,954,646 |

I recorded Python imports and counted the app modules in a clean process after registration. New imports included 179 vehicle modules, 106 boat modules, 44 barrier kinds, 18 rail bridge kinds, 13 tour sets and 10 rail tunnel kinds. The catalogues and tour register even without a place, truck or boat. The large additions came with 1041c (`e556ba14c`), 1041a (`190f595d6`) and 1041b (`c73b14ccf`).

Registration now finds the panel declarations once. The asset list uses the registered tour instead of parsing those sources again. The standalone reader retains its source lookup. Sampling the cab fronts at startup now uses one pass for centre, bow and lean. A comparison of all 17 slot records on the two affected cabs gave identical values. Most catalogue modules still load. Delaying the entire catalogue would require checking each menu and saved identifier.

I used each checkout's `build_release.stage_extension` and Python ZIP deflate over the staged files, including the guide, template and change log, without wheels. This measures the app payload only. The Windows installer and Blender were outside this test. The guide and vehicle code account for 2.69 and 1.54 MB of the 7.19 MB growth. The guide, lifting models and ground data take about 57 MB together. Their presence in the ZIP alone says nothing about startup time. I kept the offline examples and help.

**Run order here.** At 3,000 parts I ran ten alternating baseline and joined pairs for each setting, then ten mended trials per setting using the same cached model and saved farm. Load on the machine fell by the time of those last trials. Even unaffected actions got quicker. Do not attribute all of that difference to the changes. At 25,000 and 100,000 the driver rotates through all three checkouts together. The 25,000 triplets use the first repair. I then repeated both small farm cases ten times on the second repair with the same inputs. The farm rows in the table use this later repair. The first ten repair readings for each farm remain in the file. The 100,000 triplets include the import change. The ZIP figures are for that last app build.

## Timings

Medians of ten runs, in milliseconds except where marked. Each percentage compares that column with 0.2.750. Bold marks a rise of more than 10% on the join. The [raw readings](readings.jsonl) use seconds, bytes and MiB.

### 3,000 parts alone

| Action | 0.2.750 | Joined | Change | Mended | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start | 9,589.50 | 9,382.12 | -2.2% | 5,529.58 | -42.3% |
| Import | 1,312.40 | 1,115.70 | -15.0% | 602.75 | -54.1% |
| Save | 536.92 | 398.65 | -25.8% | 262.79 | -51.1% |
| Open | 985.81 | 761.07 | -22.8% | 513.44 | -47.9% |
| Tab | 1.93 | 1.36 | -29.4% | 0.44 | -77.2% |
| First click | 123.84 | 95.02 | -23.3% | 60.01 | -51.5% |
| Panel draw | 6.23 | 5.39 | -13.5% | 2.48 | -60.2% |
| Search | 5.52 | 5.63 | +2.0% | 0.22 | -96.0% |
| Build | 632.83 | 568.01 | -10.2% | 371.82 | -41.2% |
| Play one frame | 9.61 | 7.31 | -23.9% | 4.08 | -57.6% |
| Picture | 1,774.44 | 1,613.17 | -9.1% | 834.17 | -53.0% |
| Peak MiB | 861.15 | 900.67 | +4.6% | 885.51 | +2.8% |
| Project MB | 15.48 | 14.95 | -3.4% | 14.95 | -3.4% |

### 3,000 parts with a 1 km² farm

| Action | 0.2.750 | Joined | Change | Mended | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start | 7,778.15 | 7,734.90 | -0.6% | 5,950.43 | -23.5% |
| Import | 1,056.93 | 916.71 | -13.3% | 647.28 | -38.8% |
| Save | 4,379.05 | 11,377.18 | **+159.8%** | 3,385.39 | -22.7% |
| Open | 6,095.52 | 13,432.20 | **+120.4%** | 4,280.92 | -29.8% |
| Tab | 1.27 | 0.54 | -57.5% | 0.63 | -50.1% |
| First click | 86.09 | 68.31 | -20.7% | 72.70 | -15.6% |
| Panel draw | 3.76 | 3.70 | -1.6% | 2.51 | -33.2% |
| Search | 2.84 | 4.08 | **+43.7%** | 0.16 | -94.4% |
| Build | 453.75 | 491.75 | +8.4% | 400.92 | -11.6% |
| Play one frame | 6.70 | 5.60 | -16.5% | 5.22 | -22.1% |
| Picture | 2,502.16 | 2,669.43 | +6.7% | 2,291.98 | -8.4% |
| Peak MiB | 1,899.44 | 1,977.58 | +4.1% | 1,951.16 | +2.7% |
| Project MB | 35.50 | 34.97 | -1.5% | 34.97 | -1.5% |

### 25,000 parts alone

| Action | 0.2.750 | Joined | Change | Mended | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start | 5,587.35 | 5,599.08 | +0.2% | 5,202.69 | -6.9% |
| Import | 5,389.39 | 5,157.31 | -4.3% | 5,272.43 | -2.2% |
| Save | 2,100.33 | 1,884.88 | -10.3% | 2,375.28 | +13.1% |
| Open | 5,371.06 | 5,087.14 | -5.3% | 5,599.25 | +4.2% |
| Tab | 4.45 | 2.45 | -45.0% | 2.33 | -47.7% |
| First click | 550.98 | 554.89 | +0.7% | 585.05 | +6.2% |
| Panel draw | 17.38 | 18.36 | +5.7% | 8.58 | -50.7% |
| Search | 27.13 | 31.17 | **+14.9%** | 1.12 | -95.9% |
| Build | 3,313.00 | 3,501.43 | +5.7% | 3,857.12 | +16.4% |
| Play one frame | 59.02 | 60.84 | +3.1% | 55.16 | -6.5% |
| Picture | 6,671.93 | 6,804.15 | +2.0% | 6,626.24 | -0.7% |
| Peak MiB | 2,360.26 | 2,409.35 | +2.1% | 2,392.82 | +1.4% |
| Project MB | 124.77 | 120.33 | -3.6% | 120.33 | -3.6% |

### 25,000 parts with a 1 km² farm

| Action | 0.2.750 | Joined | Change | Mended | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start | 5,022.63 | 6,273.68 | **+24.9%** | 6,928.94 | +38.0% |
| Import | 6,011.85 | 7,248.98 | **+20.6%** | 8,603.47 | +43.1% |
| Save | 5,082.51 | 11,046.83 | **+117.3%** | 6,157.42 | +21.1% |
| Open | 9,419.36 | 14,638.67 | **+55.4%** | 11,054.99 | +17.4% |
| Tab | 4.46 | 2.40 | -46.1% | 2.65 | -40.5% |
| First click | 649.18 | 559.86 | -13.8% | 748.80 | +15.3% |
| Panel draw | 17.23 | 18.20 | +5.6% | 9.51 | -44.8% |
| Search | 27.80 | 32.33 | **+16.3%** | 1.26 | -95.5% |
| Build | 3,674.55 | 3,592.59 | -2.2% | 4,643.60 | +26.4% |
| Play one frame | 56.90 | 58.09 | +2.1% | 68.27 | +20.0% |
| Picture | 7,561.09 | 7,439.15 | -1.6% | 8,898.86 | +17.7% |
| Peak MiB | 3,287.88 | 3,348.35 | +1.8% | 3,312.24 | +0.7% |
| Project MB | 144.80 | 140.35 | -3.1% | 140.35 | -3.1% |

### 100,000 parts alone

| Action | 0.2.750 | Joined | Change | Mended | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start | 6,358.55 | 6,193.76 | -2.6% | 6,123.21 | -3.7% |
| Import | 29,543.35 | 27,723.11 | -6.2% | 28,243.26 | -4.4% |
| Save | 6,255.25 | 5,712.17 | -8.7% | 5,901.46 | -5.7% |
| Open | 22,574.20 | 23,376.67 | +3.6% | 23,155.92 | +2.6% |
| Tab | 19.30 | 9.01 | -53.3% | 9.88 | -48.8% |
| First click | 2,457.99 | 2,430.06 | -1.1% | 2,537.44 | +3.2% |
| Panel draw | 67.17 | 67.40 | +0.3% | 28.50 | -57.6% |
| Search | 129.06 | 160.53 | **+24.4%** | 4.61 | -96.4% |
| Build | 14,447.72 | 14,697.38 | +1.7% | 14,886.64 | +3.0% |
| Play one frame | 342.61 | 329.27 | -3.9% | 330.49 | -3.5% |
| Picture | 22,589.55 | 20,563.34 | -9.0% | 21,227.74 | -6.0% |
| Peak MiB | 7,538.13 | 7,616.80 | +1.0% | 7,625.62 | +1.2% |
| Project MB | 497.37 | 479.59 | -3.6% | 479.59 | -3.6% |

### 100,000 parts with a 1 km² farm

| Action | 0.2.750 | Joined | Change | Mended | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Start | 6,218.65 | 6,729.96 | +8.2% | 5,759.02 | -7.4% |
| Import | 29,760.26 | 27,962.74 | -6.0% | 27,456.75 | -7.7% |
| Save | 9,148.65 | 16,261.77 | **+77.8%** | 8,863.30 | -3.1% |
| Open | 31,798.30 | 39,091.50 | **+22.9%** | 31,715.90 | -0.3% |
| Tab | 21.81 | 9.50 | -56.4% | 9.88 | -54.7% |
| First click | 2,994.62 | 2,788.35 | -6.9% | 3,200.34 | +6.9% |
| Panel draw | 76.14 | 70.66 | -7.2% | 32.07 | -57.9% |
| Search | 131.49 | 165.78 | **+26.1%** | 4.96 | -96.2% |
| Build | 18,394.83 | 17,863.11 | -2.9% | 17,556.30 | -4.6% |
| Play one frame | 402.23 | 355.27 | -11.7% | 369.65 | -8.1% |
| Picture | 26,676.35 | 23,536.33 | -11.8% | 24,480.37 | -8.2% |
| Peak MiB | 8,508.03 | 8,491.94 | -0.2% | 8,609.43 | +1.2% |
| Project MB | 517.39 | 499.61 | -3.4% | 499.61 | -3.4% |
