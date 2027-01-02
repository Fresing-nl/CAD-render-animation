# 1054e – Start, open, first click, save

## For the lead

Use `--also 1050e`. Branch `task/1054e-start-and-open` started from main `338712384`. Its first change merged `origin/task/1050e-measured` (`a8f197432`). The **before** checkout is that merge, `139d711a4`. The later merge of main `b64fb6d89` brought task notes only. No queue, release, version or merge into main.

**The time goals remain open.** There is less work before the first view on both large places. The coast also saved faster in this run. The farm took longer to finish and to save. The first click on either large model still exceeded 0.2 s including the view update. A bar can appear only once Blender hands control back. The lead should treat this as partial work and check it in the installed app before deciding on a join.

## Measurements

Linux cloud machine, AMD EPYC 9V74, four CPUs of quota, 16 GiB, no GPU. Blender 5.2.3 through Python 3.13 `bpy`. One process per file per checkout, one pass, same local input files, other tests running. CPU contention varied. Small differences and the direction of individual timings need another reading on the owner's PC. All times in seconds, **before → after**.

| Project | Start | Open | Click | All | Save | Backup | Close | Unregister |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Empty | 10.71 → 9.04 | 0.0415 → 0.15 | 0.0006 → 0.0006 | 0.0421 → 0.15 | 0.0115 → 0.0495 | 0.0196 → 0.0620 | 0.0132 → 0.11 | 0.10 → 0.58 |
| Ship | 9.71 → 6.24 | 13.01 → 10.74 | 1.49 → 0.62 | 14.49 → 11.37 | 2.88 → 2.78 | 2.27 → 2.84 | 1.30 → 1.48 | 0.15 → 0.32 |
| Farm | 8.39 → 8.04 | 23.38 → 13.64 | 0.0006 → 0.0258 | 23.38 → 26.50 | 18.90 → 20.41 | 16.72 → 11.81 | 0.14 → 0.70 | 0.12 → 0.33 |
| Coast | 8.37 → 8.41 | 57.53 → 26.83 | 1.08 → 0.86 | 58.61 → 49.45 | 41.38 → 22.64 | 39.58 → 41.78 | 0.50 → 1.31 | 0.12 → 0.51 |

| Project | Input MB | Saved MB, both | Shapes still waiting at return | Finish time (s) | Mesh vertices | Faces |
| --- | --- | --- | --- | --- | --- | --- |
| Empty | 0.086 | 0.428 | 0 | 0.0000 | 0 | 0 |
| Ship | 11.191 | 151.978 | 0 | 0.0001 | 462,515 | 455,459 |
| Farm | 4.227 | 31.549 | 79 | 12.8289 | 8,201,595 | 3,374,653 |
| Coast | 37.941 | 194.146 | 261 | 21.7603 | 15,367,161 | 6,929,207 |

All four matched before and after on scene object count and the digest of mesh names, counts, coordinates, corner vertex indices and material indices. Checked the same data again after save and backup. This does not compare arbitrary shader properties, appearance on a monitor or file bytes. The last fence-pick and Full plants toggle changes do not run in this timing sequence.

**What the clock covers.** Start includes importing Blender, reading factory settings and registering the app. Open ends when `open_mainfile` returns. Click is a part selection with a known target on the ship and coast or the Structure tab on the empty file and farm, including the view layer update. All includes open, click and the remaining work, driving the timer without waiting between ticks. Save writes a new uncompressed file with no thumbnail. Backup writes a changed project through `backups.write_copy`. Close switches to the empty file. Unregister removes the add-on.

These are stand-ins. No icon launch, 4K frame, physical pointer, window freeze, first bar paint or process exit was timed. The available standalone Blender was 4.3.2 and the attempt to fetch 5.2.3 returned HTTP 403. The after run enables the window code in bpy and calls the same steps by hand. A visible timer also incurs scheduling and redraw time. A quick close or unregister here cannot establish the two-second quit limit.

### Repeat on public data

Use [bench.py](bench.py) from either checkout's root. Set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1`, include the checkout, tests and tools on `PYTHONPATH`, and keep the four disposable input files in one directory. Run `~/venv/bin/python /path/to/bench.py /path/to/farm.blend`, adding `--pieces` on this branch. Repeat per file. Use a fresh process for each. The four inputs were saved on the baseline.

- **Empty** is an empty factory project with the app registered.
- **Ship** uses `stress_ship.build` at `25k`, draft STEP import, rebuild Structure. This recipe produced 23,840 parts. Blender held 24,908 objects.
- **Farm** uses 1050e's public `tests/data/place/farmland.json`, the sample centre, 1,000 m, 2 m step, grass off, made through `make_place.make_now`.
- **Coast** uses [1054b's place script at df9d5855e](https://github.com/Fresing-nl/CAD-render-animation/blob/df9d5855e/tasks/1054/b/place.py), 1 km², 108 light copies of the 33-part test car and a full truck.

### What loads and when

| Caller | What it needs |
| --- | --- |
| App registration, the vehicle group menu and property declarations | Kind and group declarations, explicit named designs, frame definitions and facts stay available. Startup loaded 1,738 app modules against 2,169 at the merge. |
| Vehicle menus, saved choices, random selection and design lookup | The first public kind or design query completes the generated families in file order. It loads the shelves those families consult, including trucks, buses, vans, trailers, rail and machines. Multiple families can load on that first request. |
| A frame's part list or an assembly, including boat construction | First use of that shelf reads its member modules. The ship hull stays unloaded on a truck request. A failed import can be retried. |
| Search, tour, PC check | Registration keeps the operator names and static entries. A step that builds a vehicle or boat uses the same public queries as the menus. No private project or separate test catalogue. |

Compared id, title, kind, offer flag and serialized defaults for all 160 vehicles and 28 boats, including hidden designs. All matched. The first catalogue request can cost more. The cold-process test also interrupts the first read and retries with a named truck.

### Opening, picking and saving

- Ground, view plants and hand-painted faces are available synchronously. In a window the app sorts empty pieces by horizontal distance from the saved 3D view centre and fills the nearer ones first. A header bar counts outstanding shapes. Shared plant render detail follows. Full plants in view, old materials and background loads take the synchronous path when needed.
- The timer keeps identifiers, looks objects up again and checks their identity. It checks a 30 ms budget **between** shapes. A single large hedge can take longer. Undo, redo and a file switch drop the queue. Undo can bring back a partly loaded step, so missing meshes are filled again. Rendering and saving finish outstanding work. Picking a piece needs the current scene's pieces only. The first model selection has the saved tree and its row numbers ready. Ray boxes still warm in idle time.
- Save and backup keep at most 384 MiB of flat arrays during that write to restore large, singly owned fences and gardens. A key mismatch, missing attributes, an old single-look hedge or lack of room leaves the usual rebuild. The arrays never go in the file. Blender still does its write synchronously. The existing backup block check and temporary file placement are unchanged. No new saved fields or format change.
- An earlier instrumented coast run spent 23.56 s on pieces and 9.00 s on plants during open. The terrain hook included 19.15 s on pieces after save. Even the whole ship save without terrain took seconds. This branch cannot promise a 0.5 s stall ceiling or guarantee survival of every possible OS or disk failure. A safe next measurement is the installed app's native write time alone, then each save handler and the longest single shape, alongside frame gaps.

## Verification

- All 12 public compatibility sets were made and opened. The settings summaries matched and each picture was within the repository tolerance. The rerun with the 1006e save speed tests passed 20 tests. The archived-format case skipped because there are no kept format folders. Separately, the five default 1006e shuffled save orders passed, including full disk, simulated stop and backup recovery.
- 48 click tests passed, including the saved row index. The earlier vehicle discovery and vehicle behaviour run passed 19 tests. The separate cold-start test passed after narrowing the initial assertion to actual body modules. Four file-operation tests passed, including pending work at save, switching files, hedge arrays, the row index, the first hedge hit and switching to Full plants in the view.
- The guide built. The local CI plan covered the tests in 176 jobs. GitHub run status needs checking before a join.

### Independent attempts to break it

The independent tester (`/root/tester`) used separate scratch files, Blender 5.2.3 bpy and the window path. No code from that session was merged. The tester checked a project switch to Client view, two scenes with matching identifiers, six immediate rays, real undo and redo during opening, renaming and deleting pending objects, failed Save As, backup refusal, saving and reopening in different orders, painted faces and the fallback with no scratch space. A painted 101,959-face garden kept its positions, loops, UVs, tints, smoothing and material assignments. A 64 × 40 CPU Cycles still and a two-frame sequence started during piece loading matched completed renders pixel for pixel. After adding plant detail the tester repeated the still with 36 meshes pending and checked undo and redo against the fully populated file.

Findings fixed and retested included a failed catalogue import that prevented retry, a held truck on first random selection, a temporary shelf addition affecting discovery and swapped bark and leaf slots. The tester also checked six simultaneous cold lookups, search before and after, tour and PC check examples. The timed projects and these small renders do not prove every picture and film. Two actual visible windows, installed launch, native quit and the owner's graphics card still need a real-app pass.

**Model and effort.** The brief requests GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex. The specific variant and effort are unavailable for verification. High effort is appropriate for the backup, undo and deferred loading interactions.

**Handoff.** The task list on main was left to the lead. All pushes were confined to the named branch.
