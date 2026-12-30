# 0997a · Opening, saving and history · 29 Dec 2026

**Follow-up needed.** At 25,000 parts even changing to a one-part project exceeds 200 ms. The big file's resident memory barely falls on that switch.

Linux, AMD EPYC 9V74, four CPUs allowed, 16 GiB, Blender 5.2.3 bpy with Fresing registered, 08635f799. Five-run medians in ms on local storage. Like tests/test_panel_cache.py::_model, use one root, 100 parts per assembly and one shared cube mesh. Set fr_kind, fr_uid, fr_name and part group. This isolates object count from triangle count.

| Parts | Save | Backup alone | Save + backup | Switch to one part | Open from one part | RSS after switch / open (MiB) |
|---:|---:|---:|---:|---:|---:|---:|
| 2,000 | 47 | 38 | 74 | 54 | 194 | 501 / 502 |
| 10,000 | 319 | 268 | 620 | 294 | 1333 | 753 / 761 |
| 25,000 | 545 | 296 | 840 | 559 | 3039 | 1222 / 1225 |
| 100,000 | 3449 | 2017 | 5558 | 2321 | 17458 | 3562 / 3594 |

Move a part, save_as_mainfile, backups.write_copy, open_mainfile on the small file, reopen the large file and repeat. Save + backup is the paired total. RSS is process memory, which may be reused. A leak is unproven.

**Memory across the same history.** At 100k, median RSS after the final five Redos of each of the five passes was 5,091, 5,586, 6,710, 7,824 and 9,072 MiB. No new history steps were added. Even after switching to one part and collecting garbage the final spot check was 9,076 MiB. At 25k the five passes ended at 1,407, 1,409, 1,410, 1,415 and 1,415 MiB. Check allocator reuse and live allocations separately.


**Scaling.** From 25k to 100k (4×), opening took 5.7×, saving 6.3×, the backup 6.8× and switching 4.2×. Every history operation crossed 200 ms at 25k. Moving one part took 5.1× as long to undo at 100k. All 800 restored values checked out. These are observed ratios. Local load varied and some file runs overlapped history tests. The one-part file still held only three objects including its parents. 3,562 MiB resident after switching from 100k is 3.48 GiB.

**Trial at 25k.** In a throwaway file put the same cubes into 250 instances of a 100-cube mesh (shared mesh data), leaving each assembly editable as one unit. Open fell to 97 ms, save to 32 ms, backup to 30 ms and switch to 29 ms. Only suitable for fixed groups. A separate save trial feeding the unchanged model list back to models_listing.models took 390 instead of 422 ms. Copying an already saved file to a second path took 2.8 ms. That only covers a backup of the exact saved state, never unsaved edits.

## Undo and Redo

Change one property per step in table order, with ed.undo_push after each. Undo all 20 one at a time, redo all 20 and repeat five times. Each step checks the value after the operator returns. Times exclude editing and pushing. Each cell is Undo / Redo in ms.

| Edit | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Move | 220 / 215 | 1405 / 1316 | 3322 / 3386 | 16884 / 16636 |
| Rotate | 198 / 225 | 1341 / 1223 | 3490 / 3516 | 16746 / 16590 |
| Scale | 190 / 232 | 1323 / 1173 | 3364 / 3355 | 16924 / 17124 |
| Hide in render | 201 / 233 | 1275 / 1231 | 3731 / 3864 | 17632 / 18196 |
| Disable selection | 205 / 240 | 1436 / 1458 | 3800 / 3300 | 17392 / 17780 |
| Wire display | 232 / 218 | 1307 / 1341 | 3488 / 3755 | 16294 / 16334 |
| Display colour | 222 / 217 | 1317 / 1232 | 3741 / 3439 | 15530 / 16597 |
| Show name | 216 / 203 | 1203 / 1266 | 3560 / 3148 | 15625 / 15712 |
| Show wires | 194 / 217 | 1232 / 1222 | 3515 / 3225 | 15896 / 16340 |
| In front | 204 / 211 | 1152 / 1515 | 3863 / 3702 | 15700 / 16626 |
| Camera visibility | 229 / 201 | 1226 / 1349 | 3405 / 3414 | 15278 / 16260 |
| Shadow visibility | 229 / 297 | 1333 / 1280 | 3351 / 3152 | 15978 / 16113 |
| Lock X | 210 / 204 | 1393 / 1232 | 3080 / 3147 | 15917 / 16639 |
| Delta position | 218 / 270 | 1194 / 1282 | 3471 / 3231 | 16130 / 17111 |
| Group | 213 / 197 | 1244 / 1224 | 3513 / 3300 | 15569 / 16568 |
| CAD label | 208 / 191 | 1288 / 1283 | 3047 / 3373 | 15611 / 16527 |
| Last frame | 251 / 198 | 1184 / 1326 | 3339 / 3438 | 17288 / 19362 |
| Frame rate | 239 / 212 | 1227 / 1281 | 3497 / 3438 | 16337 / 17284 |
| Output width | 228 / 213 | 1127 / 1252 | 3564 / 3479 | 17482 / 16950 |
| Transparent film | 210 / 221 | 1198 / 1116 | 3599 / 3760 | 17877 / 16889 |

## Where the time goes at 25,000

Separate cProfile passes, median of five, ms. Native operators are the deepest boundary visible here. Source paths under fresing_render.

| Action | Profile | Trial and next step |
|---|---|---|
| Open | pccheck/stress.py:2173 open_mainfile, 3,512 outside nested calls. blender/screen_models.py:507 on_load 50 | 97 ms grouped. Offer to merge fixed assemblies on import, keep selectable parts separate. |
| Undo / Redo | pccheck/stress.py:2220 and pccheck/lines/scene.py:4174, ed.undo / ed.redo. On Transparent film, Python callbacks total 11 each, mostly blender/workspaces.py:841 → lock.py:254 marked (9 each). | Grouped, 53 / 62 ms. Keep one history step per completed action. The native cost was also seen in 0875b. |
| Switch | Same open_mainfile on the tiny file, 758 outside nested calls | 29 ms grouped. Give feedback while releasing the old file. |
| Save | pccheck/stress.py:2169 save_as_mainfile, 356 outside nested calls. blender/copy.py:1646 → models_listing.py:66 models 250 | 32 ms grouped. Reuse counts only with reliable invalidation on reparent, import, rename, delete, undo and load. |
| Backup | blender/backups.py:347 write_copy, 415 outside nested calls, review_things.py:472 another 80 | 30 ms grouped. Use the saved bytes only for a matching, successful save. |

After alternating tiny and 25k files with a save and a history round trip, median RSS back on tiny was 1,308 MiB after gc.collect(), with three objects left. It rose most on the first pass, then grew more slowly. Check native allocations over a longer run before treating this as lost memory.

## Limits

Default model_count (0) on synthetic roots. Repeating on 25k with model_count set to 1 gave 4,857 ms to open and 875 ms to switch under concurrent load. No UI, Windows, network disk or unique CAD meshes. The initial file pass could not write Blender thumbnail and writer preferences in the sandbox. Profile and trial runs used writable scratch settings. Undo checks individual property edits, without tool setup or redraw. No source changes. Codex GPT-6, exact picker variant and effort unavailable. The requested High effort suits this work.

## Suggested fixes

| Title | Files in blender/ | Size |
|---|---|---|
| Show the cost of keeping every fixed part separate at import | build.py, import_settings.py | M |
| Reuse unchanged model listings on save | models_listing.py, copy.py | M |
| Avoid a second serialization for a backup of the same save | backups.py, handlers.py | M |
| Track resident memory after project switches | ../pccheck/stress.py | S |
