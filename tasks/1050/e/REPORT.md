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
