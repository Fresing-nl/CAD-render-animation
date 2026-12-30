# 1024e – Inside closed truck bodies · 0893b round 2

## What cannot work as drawn

Measured on detached `claude/bold-archimedes-en66t2` at `1dfb214ed`. Paths below start at `fresing_render/core/vehicles/bodies/`. Dimensions in mm. **M** = worked out from the opened model source or its geometry. Along the body d runs from front to rear, y positive to vehicle left, z above the truck frame unless explicitly above floor.

* **M · Airport catering and mobile rooms stand on four disconnected jacks.** Select catering lifted or mobile room set, Close-up. Look at both sides at d = 300 and length − 400. Each LEVEL LEG casing ends at z −460, the top face of its chrome rod at −470. A 10 mm air gap breaks the path from frame to foot at every height. Normal's single block hides it. See `_rooms.py:257–270`, `catering.py` and `mobile_room.py` calls to `R.legs`. Run the rod inside a gland and sleeve, keep overlap at full stroke.
* **M · A trolley can roll out into the catering aisle.** Choose trolleys and look across either row in `catering.py:inside`. The top ends 1045 above floor, TROLLEY RAIL starts at 1120, already 75 clear. It runs behind the trolley against the wall. Even the nearest lip stops 10 from the wall lining. No restraint crosses the aisle face, no individual floor catch is drawn. This persists from road to maximum lift because the entire set rides on lift_box. Show a releasable retaining bar or individual wheel stops with a clear unloading position.
