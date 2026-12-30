# 1024b · Platforms on pontoons — follow the wire

## What cannot work, starting at the great cranes

**The hoists have no continuous purchase.** [Opened model] On either 7,000 t crane follow `CRANE WIRE` from the drum at x = 0.42R in `fresing_render/core/boats/ship_parts/offshore_crane.py` (O below, lines 336–342, 479–527). All four leads stop on top at 80% of boom length. All the falls start independently below. The third drum at 0.68R has no outgoing wire. The lower wheels get two straight legs each, both back to the same upper lane, no wrap, advance to the next wheel or secured end.

[Worked out] With lift 7000 (R = 10.6 m, k = 1), the open jump at the main station is **7,450 mm along the boom normal** (depth 5.75 + 0.50 + 1.20 m, lead end to upper axle plane before lateral offsets). There is no continuation to 92.5% or the nose. Count the hanging legs in Close-up and Normal, per crane — 14 + 14 main, 8 auxiliary and 4 tip. At Normal O:485 draws only four upper wheels above seven lower ones on each main. Changing the elevation or turning the complete assembly cannot reconnect these paths.

Scope — detached `claude/keen-cerf-d10wkl` at `682522201`, after both 0890c reports and all 45 entries in `tasks/0890_page/c/differences.json`. Findings only. Dimensions for a picture, never a rigging plan.
