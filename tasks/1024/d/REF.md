# 1024d · Telehandlers and lifts for people · 0891d round 2

## Where the mechanism breaks

Detached `claude/amazing-newton-jpvler` at `9aed17555`. O = opened and inspected, W = worked out from that evidence, S = search result only, G = suggested design or estimate. Paths below start at `fresing_render/core/vehicles/`, usually `machine_parts/`. Distances in mm.

**1 · The platform control cable stops on the last moving arm.** O · `scissors.py:116–132,213–220`, `scissor_electric.py:365–391`. Follow the left-hand cable on `scissor_6m` up the three Xs. The joint loops get it to 3a. Its last straight ends 100 short of the rear roller. Only an even stack gets the final loop to the platform. The box on the sliding deck has a separate tail that ends 50 above the main floor, 20 above its tread. There is no take-up for the 910 slide.

W · With lift stroke u from 0 to 4,750, sin θ = (271.5 + u)/5,400. The last cable centre ends 50 + 100 sin θ + 24 cos θ below the main floor, **79 to 152** down across the stroke. Deck travel adds another independent displacement. This is a missing connection even if the whole arm counts as attached. Take the lead across to the fixed upper pivot, then through a protected sliding return under the deck. Check odd stacks on the wider and rough machines too.
