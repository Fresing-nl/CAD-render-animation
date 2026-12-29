# 0975a – Lifting sets · second AI, GPT-6 · 29 Dec 2026
**Faults – follow-up needed.** First result on 0.2.721 (`744edcaa0`) with Blender 5.2.3 on Linux. Saved lifts and copies still under review.

1. **One shackle borrows the other’s limit.** Continue `test_gear_rating_0833a_app.py:281–289` with `_hang(sc,c,ld)`. The gear list says “the shackle has no WLL”. Rigging gives both 8.50 t and Check and sheet show C4 **29% green**. `core/gear_points.py:214–218` picks the known limit, `blender/gear_rating.py:769` skips the other piece and `blender/lifting_rig.py:1264–1277` drops `not_checked`.

**Fix M** · Keep each shackle’s own limit and show unchecked pieces in C4 | `gear_points.py`, `gear_rating.py`, `lifting_rig.py`, `core/lifting_path.py`
