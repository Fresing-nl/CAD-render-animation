# The price of a square kilometre

The first joined build wrote a 40.9 MB file. The largest extra meshes were copies of tree shapes. The app now saves their recipes and rebuilds those meshes when the file opens. It also shares matching crowns across ages. The save and reopen test checks a beech in October.

In the two-core check the main file took 9,296,899 bytes and the joined file 12,399,850 bytes. Both runs shared this machine with other tests. The main and joined builds took 60.9 and 81.7 seconds. Peak process memory through Make was 2,283,944 and 2,642,312 KiB. Picture times were noisy, 35.4 and 17.6 seconds.

Both use the project's Blender Python, a fresh empty scene, the same invented heights and map, the same far land and 640 × 360 Cycles camera at three samples with denoising. The requested 1,000 m square has one metre between samples and is rounded to complete tiles. The mixed square has a truss crossing, two watercourses, housing, a church, a cycle path, a hill road and a tunnel. Existing optional extras like parked cars stay at factory defaults on both sides.

## Repeat the comparison

Use the project Python with Blender 5.2.3. Keep the script from this branch and run it from each checkout. The main comparison uses `8dfd5e12f`. The next sync up to `b64072c54` changed the task list only. Use separate empty output directories outside the repository.

```bash
script="$PWD/tasks/1035/z/views.py"
mkdir -p "$out/main" "$out/joined"
(cd "$main_checkout" && OPENBLAS_NUM_THREADS=1 ~/venv/bin/python "$script" whole "$out/main" 1000)
OPENBLAS_NUM_THREADS=1 ~/venv/bin/python "$script" whole "$out/joined" 1000
```

Set `out` and `main_checkout` to absolute paths first. For the six comparisons replace `whole` with `bridge`, `chapel`, `canal`, `pass`, `bore` or `park` and use 240 for the side. The three views use the same local camera positions for both versions. JPEGs alone go in the repository.

The first number after MADE is wall time in seconds from just before making the invented place to the end of Make. It includes the source map and the distant land. The last number is Linux peak resident memory through Make in KiB, including Blender. SIZE is the actual saved copy in bytes. VIEW measures the Cycles render and writing the JPEG after that save. These timings do not include starting Python or registering the app.
