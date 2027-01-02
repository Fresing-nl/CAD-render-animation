# 1042c · Boats and work ships

## Design

Join 0892c, d, e, f and 0890e1 in that order. Keep current ship limits, frame tests and hardware fixes. The independent reviewer compares the two-pod harbour tug and the long-foredeck crew vessel with reference pictures and drawings. No repository edits by the reviewer. The worker owns code, tests, pictures and reports. Distances are in metres, turns in degrees, water at z = 0.

## Joining on main 897ab9246

- 0892c · 9436722b6 · 198 passed in the three new files. Kept the newer split frame tests, scheduler and generated lists. Combined finer lettering on curved hulls with the current fallback for long names. The 12 m three-engine console boat with arch measured 36,426 / 3,674 triangles at Normal / Light, the cabin boat 34,752 / 3,430. Both now fit. Older dimensional differences from individual reference craft remain listed in the 0892c report.
- 0892d · 346768591 · 76 passed. Kept current wood and rust, added concrete and stone. Both boat reports retained. The short pusher now draws 1.04 m light, estimated for the 140 t reference (formerly 224 t at 1.55 m). User-set loaded draught remains available. Kept recorded boat times from both branches and current frame timings. Kept main's step data over unrelated regenerated train and crane entries.
- 0892e · 2926e7df4 · Kept main’s hull plating, house overhangs and paints, the Far simplifier, and the offshore cameras and lettering. Five attachment tests exposed gaps after thinning cargo. The supply bridge now allows 21,000 triangles at Normal to leave its cargo intact. Bagged goods keep their supporting faces at Normal. The four short cabin pipes on the crew vessel now land in deck sockets (1023). A new check reproduced the 34 mm gap before the repair. All 39 boat kit tests passed.
  All 103 offshore checks passed in 419 s. Splitting this file for the runners.
- 0892f · 2c334fcb0 · 103 passed in 470 s. Retained the newer check for a missing deck width field, combined camera sets and added smooth finishes alongside ship paint. No duplicate material keys. Preserved main’s crane step data. Water sprayed from a cannon stays outside the steel envelope test. The four split offshore files passed again (21, 27, 29 and 26). Split small craft into three groups, two already timed and the last timing underway. Sailing heel, hood and parasol detail remain on the list after the first two.
