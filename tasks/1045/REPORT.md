# 1045 · Rail by country

[37 views for approval](REVIEW.md) · [Work in order, newest first](PROGRESS.md) · [References and estimates](REF.md) · [Where the code lives](../layout/1045.md)

## Handoff

Built on `task/1045-rail-by-country` from `origin/lead/join-c` at a77a7f9c6. Main still reported 0.2.758 at the start. Read task 1045 on main and fetched main again at the end (3c63a3075). Its brief is unchanged. The trial comparison with main reported a conflict in **TASKS.md** only. The lead should keep the current status of the other tasks when joining the work. Automatic approval review refused the separate running-status push to main because this task was restricted to the branch. The running row is on the task branch only.

Every push used `[skip ci]`. Waiting for the owner to judge the pictures. No full run, queue or merge. No change to release numbers. The brief requested GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose a picker or effort setting, so I cannot verify that selection.

## What to try

1. Open Surroundings maker, Outdoor, Railway tracks. A new real place with no railway of your own takes the map tracks, platforms and signs. Existing hand-drawn tracks take priority. For a small offline example see the Swedish line in `tests/test_make_place.py`.
2. Pick a track. Leave **Train** alone and try **Line equipment** on **This line**, then on **All lines**. The second button changes train choices only for lines of the same kind. **From the place** restores the local default. Under **More** try a platform, noise wall, relay house and crossing sign at a point. Press again to take one out. Use **Automatic power** to clear a track's explicit supply.
3. Pick a metro or tram and use Random for that type. The same place supplies one usual fleet per type. Metro power recorded on the map can call for another fleet. The ready-made list also offers all sixteen directly. These are editable cars and sections. **Inside colours** changes fabric, poles, floor, walls and light as a set.
4. There are ten country rows for trackside equipment. A line override leaves track gauge and user-picked bridges alone. Five additional bridge types have their own picker pictures. Short and long mapped crossings outside the 40–110 m range use the ordinary deck. The suggestions for a bridge drawn by hand still go through the existing fit check.

## Independent looks

Compared with the photos, section drawing and film in [the reference note](REF.md). A separate read-only reviewer did no modelling.

* First look found triangles across Burrow's windows and tilted sills. Tightening the curved mesh fixed both. Petal needed running strips and live guide bars, now present on the track and the display stand. The reviewer could distinguish the high and low floors and six interiors.
* Second look confirmed both repairs. Kiln had dark triangles in separate panes and a mast partly hid Japan's speed board. The same glazing fault showed up on Ripple. I switched those two designs to a continuous glass band, moved the board and widened the US view. The reviewer checked the last pictures and confirmed the repairs. There is still grain in some glass, especially on Fjord. The bridge pictures crop the ends to show the braces.

## Checks and measurements

Cloud Linux, Intel Xeon Platinum 8573C, four-CPU quota. Python 3.13.5, Blender 5.2.3 as a Python module, Cycles on CPU. All test land, stock and places are invented. Reference material stayed outside the repository.

* In the 440 rail-side, overhead, scene and train-page checks, 426 passed on the first run. Fixed the platform furniture helper name, wall material lookup in the test, overlapping faces at the sign tips, and the missing motor on Burrow. All 14 failed cases passed in the targeted reruns (11 and 50 checks, with overlap).
* Eight regional checks plus two place tests. The first map test found that the terrain already carried its net so the fittings were skipped. After the fix the mapped Swedish railway passed including wire, platform and project change tracking. Also checked adding and removing fittings, reusing the emptied collection, train power, couplings, saved choices and car counts and cab counts on all sixteen trains. Six final fleet, buffer and field checks passed.
* Five bridge types with both decks and one and two tracks, interference, wire clearance and suggestions. Of 47 checks, 45 passed at first. The US wire hit the portal on short lattice spans. Raising the minimum upper chord from 8.6 to 9.6 m cleared both cases. All 13 lattice and added wire checks passed on rerun.
* Updated the existing PC check and tour, regenerated the function and tour lists and ran `tools/compat_fields.py --record`. The three temporary picker fields are marked derived. Applied choices live in the track data. No new window. Of the 56 guide, function, tour and compatibility checks, 54 passed together. Two had loaded the field list before classification. Both passed in the separate six-check run against the final file. No unclassified fields remain.
* The 37 comparison JPEGs total 2,638,122 bytes. The largest is 100,765 bytes. The five 240 × 180 picker thumbnails total 53,772 bytes. The six full interior renders took 35–79 seconds each after setup. One Ember car used 1,326,718 triangles and took 62 seconds to prepare. Reed took 43.5 seconds and Kiln 122.0 seconds from scene setup to a finished side view. Concurrent drawing and tests shared the CPU. Timing varies with that load.

## Limits

Country assignments and many small details are estimates for illustration. Places in the same country start alike. The map can override power. A fixed crossing sign has no gate or light animation. Platform edges follow the fleet, subject to track clearance. Existing placed trains keep their colours. The side views show full trams and representative metro cars on a display track, with folded pantographs. The approaches show the infrastructure separately. I did not verify a live map download, a desktop tour, Windows, or a full release build.
