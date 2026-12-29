# 0997a · Opening, saving and history · 29 Dec 2026

**Follow-up needed.** At 25,000 parts even changing to a one-part project exceeds 200 ms. The big file's resident memory barely falls on that switch.

Linux, AMD EPYC 9V74, four CPU quota, 16 GiB, Blender 5.2.3 bpy with Fresing registered, 08635f799. Five-run medians in ms on local storage. Like tests/test_panel_cache.py::_model, use one root, 100 parts per assembly and one shared cube mesh. Set fr_kind, fr_uid, fr_name and part group. This isolates object count from triangle count.

| Parts | Save | Backup alone | Save + backup | Switch to one part | Open from one part | RSS after switch / open (MiB) |
|---:|---:|---:|---:|---:|---:|---:|
| 2,000 | 47 | 38 | 74 | 54 | 194 | 501 / 502 |
| 25,000 | 545 | 296 | 840 | 559 | 3039 | 1222 / 1225 |

Move a part, save_as_mainfile, backups.write_copy, open_mainfile on the small file, reopen the large file and repeat. Save + backup is the paired total. RSS is process memory, which may be reused. A leak is unproven.
