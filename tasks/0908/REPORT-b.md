# 0908b – report (22 t; the walking one follows after the owner's answer)

**State (26 Dec 2026):** the 22 t on tracks is ready for his look: page `tasks/0908_page/b/index.html`, private: https://claude.ai/artifact/DCGJKvRg85VSTXT4jh5c4t. Branch `claude/awesome-euler-96bbmz` (starts from 0891h's `claude/eloquent-cori-5v56x9`, merged 0891b's at `58884d31e`). `offered=False` until his OK. No `[full run]` yet, nothing queued.

**What is new:** house, counterweight, engine side, cab, tracks, cylinders, boom, stick, links, pipes and hoses, bucket and coupler, all drawn from numbers (`tasks/0908/EXCAVATOR-WAY.md` says how, `tasks/layout/0908b.md` where).

**Rounds against photos of real ones** (links on the page): three; the last by a helper that did not build it. Its ten largest differences, all mended: hoses missing at the boom's foot · the bucket's ears and beam ended bluntly · bucket sunk in the floor in the pictures · thick bar in the front window and a roof like a lid ·
few and equal hoses at the stick · black strips like tape on the bucket · loose-looking plates at the rollers · closed exhaust, plain hood · mirror too low · thin lettering.

**Measured** (web machine, 4 cores)
- Against the maker's sheet: every main size within 29 mm on the page (the test allows 32) (`tests/test_excavator_22.py`), the list is on the page.
- Triangles: Close-up 199,552 (limit 200,000), Normal 50,571 (60,000); no piece over its own limit, so none is thinned.
- Smooth surfaces (`tools/smooth_check.py`): counterweight, hood, cab roof, doors and sides 0 faults. Left and named: rubber seals of the panes, bucket edge, cylinder eyes, levers, arm rests, seat, air cleaner: rims of a few mm drawn in few steps. Uneven on purpose: grip plates, tracks, bolts, hoses.
- Nothing touches anything: boom at −45 / 0 / 30 / 55° × 3 stick × 3 bucket positions, with and without coupler and two-piece boom; every tool on it from end to end. Nothing hangs loose.

**Faults found on the way, mended**
- `kit.py` (shared): some corners of a smoothed piece had no direction at all → black spots, on the forklift too.
- With the boom fully up its hoses went through the valve cover (22 mm). A crane jib slid out did not count in the machine's stated size.

**Open**
- A boom in two pieces has no hoses to its two lower cylinders yet (they lie flat there and need another way): 0908c.
- The hammer's chisel can be folded into the boom (stick below −147°, tool below −85°): the frame checks a tool against the machine, not against its own arm (`machine_space.py`, 0908a's file).
- `test_machine_looks.py` (forklift, 0891b) fails here by 2.4 mm at one wheel arch: this branch holds an older state of 0891b; its newest passes. Taking it in now clashes with 0891h's files; it settles when both are on `main`.
- Queue only when 0891h and 0891b are on `main`.

**Who did what:** one session; one helper for the last look (findings only). Model and effort as in the brief.
