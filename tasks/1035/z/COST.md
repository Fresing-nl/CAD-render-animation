# The price of a square kilometre

| Same square | main | Joined | Joined / main |
| --- | ---: | ---: | ---: |
| Time to make, seconds | 29.09 | 42.55 | 1.46× |
| Peak memory through Make, MiB | 2,236.49 | 2,748.30 | 1.23× |
| Saved file, MB | 9.30 | 12.40 | 1.33× |
| Picture, seconds | 7.13 | 7.70 | 1.08× |

The table uses fresh processes, one after the other, after the other tests stopped. The three longest Blender steps in the joined run were the details of the place (6.27 s), the plants (6.18 s), the ground (5.80 s). The worker also spent 3.05 s in the stage that includes water, relief and crossing fits. These are elapsed times on the Linux CPU here. A single picture is sensitive to scheduling.

The fit now indexes nearby streets, buildings and access points, and only visits planting parcels that touch a tile. It reuses parcel masks within 32 MiB. Plant meshes share a recipe per species, variation, season and level of detail. Large places sample the mountain relief at up to two metres and apply it back to the original ground grid. Roads and surveyed ground keep their resolution.

## During development

The first joined build wrote a 40.9 MB file. The largest extra meshes were copies of tree shapes. The app now saves their recipes and rebuilds those meshes when the file opens. It also shares matching crowns across ages. The save and reopen test checks a beech in October.

In the two-core check the main file took 9,296,899 bytes and the joined file 12,399,850 bytes. Both runs shared this machine with other tests. The main and joined builds took 60.9 and 81.7 seconds. Peak process memory through Make was 2,283,944 and 2,642,312 KiB. Picture times were noisy, 35.4 and 17.6 seconds.

Both use the project's Blender Python, a fresh empty scene, the same invented heights and map, the same far land and 640 × 360 Cycles camera at three samples with denoising. The requested 1,000 m square has one metre between samples and is rounded to complete tiles. The mixed square has a truss crossing, two watercourses, housing, a church, a cycle path, a hill road and a tunnel. Existing optional extras like parked cars stay at factory defaults on both sides.

## Repeat the comparison

Use the project Python with Blender 5.2.3. Keep the script from this branch and run it from each checkout. The main comparison uses `8dfd5e12f`. The next sync up to `b64072c54` changed the task list only. Use separate empty output directories outside the repository.

```bash
script="$PWD/tasks/1035/z/views.py"
mkdir -p "$out/main" "$out/joined"
(cd "$main_checkout" && OPENBLAS_NUM_THREADS=1 ~/venv/bin/python "$script" cost "$out/main" 1000)
OPENBLAS_NUM_THREADS=1 ~/venv/bin/python "$script" cost "$out/joined" 1000
```

From 1041f onward, `cost` keeps the original map used for this table. Use `whole` to see the expanded neighbourhoods. Set `out` and `main_checkout` to absolute paths first. For the six comparisons replace `cost` with `bridge`, `chapel`, `canal`, `pass`, `bore` or `park` and use 240 for the side. The three views use the same local camera positions for both versions. JPEGs alone go in the repository.

The first number after MADE is wall time in seconds from just before making the invented place to the end of Make. It includes the source map and the distant land. The last number is Linux peak resident memory through Make in KiB, including Blender. SIZE is the actual saved copy in bytes. VIEW measures the Cycles render and writing the JPEG after that save. These timings do not include starting Python or registering the app.
