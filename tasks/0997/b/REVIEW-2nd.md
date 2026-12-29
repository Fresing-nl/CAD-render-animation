# 0997b · Panels, search and picking · 29 Dec 2026

**Follow-up needed.** Rebuilding Structure crosses 200 ms at 25,000 parts.

edfe1b831, Linux, AMD EPYC 9V74, four CPUs allowed, 16 GiB. Blender 5.2.3 bpy, Fresing registered, All functions. Reopen the four 0997a files, one root, 100 uniquely named cubes per assembly. Median of five per operation. Times cover Python and the Blender data calls it makes.


| Action in ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Rebuild from cold tree | – | – | 520.40 | – |
| Expand all | – | – | 96.14 | – |
| Show open rows | – | – | 65.76 | – |
| Search P000111 | – | – | 55.27 | – |
