# 1024c · Boat lifts, slipways and docks · 0900a round 3

## Where the load path breaks

**The single post comes up through the boat.** W · On the page's 2,950 mm wide RIB the axis of PILE is (0,0). SLEEVE, the arms and the swing centre are at (0,−2,125) mm. The post misses its sleeve by 2,125 mm centre to centre at **every** height and swing. Hide the hull in the outside position and look along x. The post stands between the arms. At zero swing it runs through the hull envelope. See `jetty.py:217–253`, `kit.py:366`, `tools/shipyard_shots.py` WIDE. Moving the post alone still leaves the fixed RACK across the annular sleeve. A guided carriage and a separate turning collar need two distinct bearing surfaces.

**Neither davit can wind in its hook as drawn.** W · Follow either rope in `jetty.py:261–302`. The part from the hand drum stops over the post. The fall starts at the head. Between them the missing horizontal run is half the boat width + 780 − post radius in mm. At hooks +500 the lower rope point is at high −170, the upper at high −175 or −210. The fall has already shrunk to zero at +495 or +460, then reverses by 5 or 40 mm. Swinging to 180° adds 60 mm sideways error because the 30 mm offset turns at the head only. These are separate from the hand gear and hook details already listed in round 2.

**The pile lift cables miss the winding drums.** W · `jetty.py:94–115`. At each station the drum axis is 110 + pile radius outboard of the fall, and 70 higher. Even allowing 87 for the outer wrap and 5 for wire radius leaves at least 158 or 187 mm of air radially (pile radii 130 or 160). The separation is independent of cradle travel. Trace the wire back from either lug. There is no intervening sheave.

**Both air hoses stay up when the floating lift dives.** W · `jetty.py:180–190`. Compare the last point of AIR HOSE with the same point on the moving tank deck. One is fixed, the other loses exactly the commanded descent, up to draught + 580 mm. This concerns the air connection, not the buoyancy change already made.

Measured from the detached `claude/zen-planck-9rkuq3` at `5acd6f91e`. Paths without prefixes are under `fresing_render/core/shipyard/`. O = opened and seen, S = search result only, W = worked out from the model or stated facts, G = suggested visual dimensions or judgement. All dimensions in mm unless marked. This is a picture review, no load ratings or operating instructions.
