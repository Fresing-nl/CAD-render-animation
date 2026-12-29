# 0997a · Opening, saving and history · 29 Dec 2026

**Follow-up needed.** At 25,000 parts even changing to a one-part project exceeds 200 ms. The big file's resident memory barely falls on that switch.

Linux, AMD EPYC 9V74, four CPU quota, 16 GiB, Blender 5.2.3 bpy with Fresing registered, 08635f799. Five-run medians in ms on local storage. Like tests/test_panel_cache.py::_model, use one root, 100 parts per assembly and one shared cube mesh. Set fr_kind, fr_uid, fr_name and part group. This isolates object count from triangle count.

| Parts | Save | Backup alone | Save + backup | Switch to one part | Open from one part | RSS after switch / open (MiB) |
|---:|---:|---:|---:|---:|---:|---:|
| 2,000 | 47 | 38 | 74 | 54 | 194 | 501 / 502 |
| 10,000 | 319 | 268 | 620 | 294 | 1333 | 753 / 761 |
| 25,000 | 545 | 296 | 840 | 559 | 3039 | 1222 / 1225 |
| 100,000 | 3449 | 2017 | 5558 | 2321 | 17458 | 3562 / 3594 |

Move a part, save_as_mainfile, backups.write_copy, open_mainfile on the small file, reopen the large file and repeat. Save + backup is the paired total. RSS is process memory, which may be reused. A leak is unproven.

**Scaling.** From 25k to 100k (4×), opening took 5.7×, saving 6.3×, the backup 6.8× and switching 4.2×. These are observed ratios. Local load varied and some file runs overlapped history tests. The one-part file still held only three objects including its parents. 3,562 MiB resident after switching from 100k is 3.48 GiB.

**Trial at 25k.** In a throwaway file put the same cubes into 250 meshes of 100 cubes each (shared mesh data), leaving each assembly editable as one unit. Open fell to 97 ms, save to 32 ms, backup to 30 ms and switch to 29 ms. Only suitable for fixed groups. A separate save trial feeding the unchanged model list back to models_listing.models took 390 instead of 422 ms. Copying an already saved file to a second path took 2.8 ms. That only covers a backup of the exact saved state, never unsaved edits.

## Undo and Redo

Change one property per step in table order, with ed.undo_push after each. Undo all 20 one at a time, redo all 20 and repeat five times. Each step checks the value after the operator returns. Times exclude editing and pushing. Each cell is Undo / Redo in ms. A dash means still running.

| Edit | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Move | 220 / 215 | – | – | – |
| Rotate | 198 / 225 | – | – | – |
| Scale | 190 / 232 | – | – | – |
| Hide in render | 201 / 233 | – | – | – |
| Disable selection | 205 / 240 | – | – | – |
| Wire display | 232 / 218 | – | – | – |
| Display colour | 222 / 217 | – | – | – |
| Show name | 216 / 203 | – | – | – |
| Show wires | 194 / 217 | – | – | – |
| In front | 204 / 211 | – | – | – |
| Camera visibility | 229 / 201 | – | – | – |
| Shadow visibility | 229 / 297 | – | – | – |
| Lock X | 210 / 204 | – | – | – |
| Delta position | 218 / 270 | – | – | – |
| Group | 213 / 197 | – | – | – |
| CAD label | 208 / 191 | – | – | – |
| Last frame | 251 / 198 | – | – | – |
| Frame rate | 239 / 212 | – | – | – |
| Output width | 228 / 213 | – | – | – |
| Transparent film | 210 / 221 | – | – | – |
